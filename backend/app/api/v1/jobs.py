import asyncio
import io
import json
import zipfile
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.models import Job, is_expired
from app.db.session import SessionLocal, get_db
from app.exporters import (
    CsvExporter,
    JsonExporter,
    PdfExporter,
    TextExporter,
    XlsxExporter,
    ZipExporter,
)
from app.schemas.job import JobCreateRequest, JobDetailResponse, JobResponse
from app.schemas.result import ScrapingResult
from app.security.rate_limiter import (
    IPRateLimiter,
    check_export_rate_limit,
    check_job_creation_rate_limit,
)
from app.security.ssrf import SSRFSecurityError
from app.services.job_service import JobQueueFullError, ServiceShuttingDownError, job_service

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(check_job_creation_rate_limit)],
)
async def create_job(
    request: JobCreateRequest,
    raw_req: Request,
    db: Session = Depends(get_db),
):
    """Creates and starts an asynchronous web scraping job using the bounded worker queue."""
    client_ip = IPRateLimiter.get_client_ip(raw_req)
    try:
        job = await job_service.submit_job(
            db=db,
            url=request.url,
            mode=request.mode,
            client_ip=client_ip,
        )
        return job
    except (JobQueueFullError, ServiceShuttingDownError) as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e),
            headers={"Retry-After": "5"},
        )
    except SSRFSecurityError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid job request: {e}")


@router.get("", response_model=list[JobResponse])
def list_jobs(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    """Retrieves recent scraping jobs."""
    jobs = db.query(Job).order_by(Job.created_at.desc()).limit(limit).all()
    return jobs


@router.get("/{job_id}", response_model=JobDetailResponse)
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """Retrieves current job status, execution metrics, and events."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job


@router.get("/{job_id}/events")
async def stream_job_events(job_id: str, db: Session = Depends(get_db)):
    """Server-Sent Events (SSE) streaming real-time job progress transitions."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    if is_expired(job.expires_at):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Scraping job results have expired and are no longer available.",
        )

    async def event_generator() -> AsyncGenerator[str]:
        # If job is already in a terminal state, yield immediate terminal event
        if job.status in ("completed", "failed"):
            initial_event = {
                "job_id": job.id,
                "stage": "READY" if job.status == "completed" else "FAILED",
                "message": "Job already completed."
                if job.status == "completed"
                else (job.error_message or "Job failed."),
                "is_terminal": True,
                "status": job.status,
                "duration_ms": job.duration_ms,
            }
            yield f"event: {job.status}\ndata: {json.dumps(initial_event)}\n\n"
            return

        # Otherwise listen to live events
        listener_queue = await job_service.register_listener(job_id)
        try:
            # Send current running status immediately on connect/reconnect so client is synchronized
            with SessionLocal() as db_session:
                cur_job = db_session.query(Job).filter(Job.id == job_id).first()
                if cur_job and cur_job.status in ("completed", "failed"):
                    initial_event = {
                        "job_id": cur_job.id,
                        "stage": "READY" if cur_job.status == "completed" else "FAILED",
                        "message": "Job already completed."
                        if cur_job.status == "completed"
                        else (cur_job.error_message or "Job failed."),
                        "is_terminal": True,
                        "status": cur_job.status,
                        "duration_ms": cur_job.duration_ms,
                    }
                    yield f"event: {cur_job.status}\ndata: {json.dumps(initial_event)}\n\n"
                    return
                elif cur_job:
                    yield f"event: progress\ndata: {json.dumps({'job_id': job_id, 'stage': cur_job.status.upper(), 'message': f'Job is currently {cur_job.status}.', 'is_terminal': False})}\n\n"

            while True:
                try:
                    event = await asyncio.wait_for(listener_queue.get(), timeout=30.0)
                    event_type = "progress"
                    if event.get("is_terminal"):
                        event_type = event.get("stage", "completed").lower()

                    yield f"event: {event_type}\ndata: {json.dumps(event)}\n\n"

                    if event.get("is_terminal"):
                        break
                except TimeoutError:
                    # Check if job reached terminal state in database during wait
                    with SessionLocal() as db_session:
                        cur_job = db_session.query(Job).filter(Job.id == job_id).first()
                        if cur_job and cur_job.status in ("completed", "failed"):
                            term_event = {
                                "job_id": cur_job.id,
                                "stage": "READY" if cur_job.status == "completed" else "FAILED",
                                "message": cur_job.error_message or "Job completed.",
                                "is_terminal": True,
                                "status": cur_job.status,
                                "duration_ms": cur_job.duration_ms,
                            }
                            yield f"event: {cur_job.status}\ndata: {json.dumps(term_event)}\n\n"
                            break
                    # Keep-alive ping
                    yield ": ping\n\n"
        finally:
            await job_service.unregister_listener(job_id, listener_queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{job_id}/result", response_model=ScrapingResult)
def get_job_result(job_id: str, db: Session = Depends(get_db)):
    """Retrieves full normalized scraping result payload for a completed job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    if is_expired(job.expires_at):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Scraping job results have expired and are no longer available.",
        )

    if job.status == "failed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Scraping job failed with error [{job.error_code}]: {job.error_message}",
        )
    if job.status != "completed" or not job.result_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Scraping job is still in progress (current status: {job.status})",
        )

    try:
        data_dict = json.loads(job.result_data)
        return ScrapingResult(**data_dict)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to parse result payload: {e}"
        )


@router.get("/{job_id}/download/{fmt}", dependencies=[Depends(check_export_rate_limit)])
def download_result(job_id: str, fmt: str, db: Session = Depends(get_db)):
    """Generates and downloads the extracted data in the requested export format."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    if is_expired(job.expires_at):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Scraping job results have expired and are no longer available.",
        )

    if job.status != "completed" or not job.result_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Job is not completed yet.")

    result = ScrapingResult(**json.loads(job.result_data))
    clean_fmt = fmt.lower().strip()

    if clean_fmt == "json":
        content = JsonExporter.export(result)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=websift-{job_id}.json"},
        )

    elif clean_fmt == "csv":
        # Package individual CSV datasets into a zip bundle
        csv_datasets = CsvExporter.export_all_datasets(result)
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, cdata in csv_datasets.items():
                zf.writestr(fname, cdata)
        return Response(
            content=zip_buf.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=websift-csv-{job_id}.zip"},
        )

    elif clean_fmt == "xlsx":
        content = XlsxExporter.export(result)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=websift-{job_id}.xlsx"},
        )

    elif clean_fmt == "pdf":
        content = PdfExporter.export(result)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=websift-{job_id}.pdf"},
        )

    elif clean_fmt in ("txt", "text"):
        content = TextExporter.export_txt(result)
        return Response(
            content=content,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=websift-{job_id}.txt"},
        )

    elif clean_fmt in ("markdown", "md"):
        content = TextExporter.export_markdown(result)
        return Response(
            content=content,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=websift-{job_id}.md"},
        )

    elif clean_fmt == "html":
        content = TextExporter.export_html(result)
        return Response(
            content=content,
            media_type="text/html; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=websift-{job_id}.html"},
        )

    elif clean_fmt == "zip":
        content = ZipExporter.export(result)
        return Response(
            content=content,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=websift-bundle-{job_id}.zip"},
        )

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format '{fmt}'. Valid formats: json, csv, xlsx, pdf, txt, markdown, html, zip",
        )


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
def delete_job(job_id: str, db: Session = Depends(get_db)):
    """Deletes job, database records, and associated temporary files."""
    deleted = job_service.delete_job(db=db, job_id=job_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return {"message": f"Job {job_id} successfully deleted."}
