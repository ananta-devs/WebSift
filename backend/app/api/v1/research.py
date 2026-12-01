import asyncio
import io
import json
import zipfile
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.models import ResearchJob, ResearchSource, is_expired
from app.db.session import SessionLocal, get_db
from app.research.discovery import QueryValidationError
from app.research.exporters import (
    ResearchCsvExporter,
    ResearchJsonExporter,
    ResearchPdfExporter,
    ResearchTextExporter,
    ResearchXlsxExporter,
    ResearchZipExporter,
)
from app.research.schemas import (
    ResearchJobCreateRequest,
    ResearchJobDetailResponse,
    ResearchJobResponse,
    ResearchResultSchema,
    ResearchSourceSchema,
)
from app.research.service import (
    ResearchJobQueueFullError,
    ResearchServiceShuttingDownError,
    research_service,
)
from app.security.rate_limiter import (
    IPRateLimiter,
    check_export_rate_limit,
    check_job_creation_rate_limit,
)

router = APIRouter(prefix="/research/jobs", tags=["Topic Research"])


@router.post(
    "",
    response_model=ResearchJobResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(check_job_creation_rate_limit)],
)
async def create_research_job(
    request: ResearchJobCreateRequest,
    raw_req: Request,
    db: Session = Depends(get_db),
):
    """Creates and starts an asynchronous topic research job."""
    client_ip = IPRateLimiter.get_client_ip(raw_req)
    try:
        job = await research_service.submit_job(
            db=db,
            query=request.query,
            category=request.category,
            language=request.language,
            time_range=request.time_range,
            safesearch=request.safesearch,
            source_limit=request.source_limit,
            mode=request.mode,
            client_ip=client_ip,
        )
        return job
    except (ResearchJobQueueFullError, ResearchServiceShuttingDownError) as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e),
            headers={"Retry-After": "5"},
        )
    except QueryValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid research request: {e}")


@router.get("", response_model=list[ResearchJobResponse])
def list_research_jobs(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    """Retrieves recent topic research jobs."""
    jobs = db.query(ResearchJob).order_by(ResearchJob.created_at.desc()).limit(limit).all()
    return jobs


@router.get("/{job_id}", response_model=ResearchJobDetailResponse)
def get_research_job_status(job_id: str, db: Session = Depends(get_db)):
    """Retrieves current research job status, events, and metrics."""
    job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research job not found")
    return job


@router.get("/{job_id}/events")
async def stream_research_job_events(job_id: str, db: Session = Depends(get_db)):
    """Server-Sent Events (SSE) streaming live topic research progress transitions."""
    job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research job not found")

    if is_expired(job.expires_at):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Research job results have expired and are no longer available.",
        )

    async def event_generator() -> AsyncGenerator[str]:
        if job.status in ("completed", "completed_with_warnings", "failed"):
            term_stage = "READY" if job.status != "failed" else "FAILED"
            msg = "Research job finished." if job.status != "failed" else (job.error_message or "Research failed.")
            initial_event = {
                "job_id": job.id,
                "stage": term_stage,
                "message": msg,
                "is_terminal": True,
                "status": job.status,
                "duration_ms": job.duration_ms,
            }
            yield f"event: {job.status}\ndata: {json.dumps(initial_event)}\n\n"
            return

        listener_queue = await research_service.register_listener(job_id)
        try:
            with SessionLocal() as db_session:
                cur_job = db_session.query(ResearchJob).filter(ResearchJob.id == job_id).first()
                if cur_job and cur_job.status in ("completed", "completed_with_warnings", "failed"):
                    initial_event = {
                        "job_id": cur_job.id,
                        "stage": "READY" if cur_job.status != "failed" else "FAILED",
                        "message": "Research completed." if cur_job.status != "failed" else cur_job.error_message,
                        "is_terminal": True,
                        "status": cur_job.status,
                        "duration_ms": cur_job.duration_ms,
                    }
                    yield f"event: {cur_job.status}\ndata: {json.dumps(initial_event)}\n\n"
                    return
                elif cur_job:
                    yield f"event: progress\ndata: {json.dumps({'job_id': job_id, 'stage': cur_job.status.upper(), 'message': f'Research is currently {cur_job.status}.', 'is_terminal': False})}\n\n"

            while True:
                try:
                    event = await asyncio.wait_for(listener_queue.get(), timeout=30.0)
                    event_type = "progress"
                    if event.get("is_terminal"):
                        event_type = event.get("status", "completed").lower()

                    yield f"event: {event_type}\ndata: {json.dumps(event)}\n\n"

                    if event.get("is_terminal"):
                        break
                except TimeoutError:
                    with SessionLocal() as db_session:
                        cur_job = db_session.query(ResearchJob).filter(ResearchJob.id == job_id).first()
                        if cur_job and cur_job.status in ("completed", "completed_with_warnings", "failed"):
                            term_event = {
                                "job_id": cur_job.id,
                                "stage": "READY" if cur_job.status != "failed" else "FAILED",
                                "message": cur_job.error_message or "Research completed.",
                                "is_terminal": True,
                                "status": cur_job.status,
                                "duration_ms": cur_job.duration_ms,
                            }
                            yield f"event: {cur_job.status}\ndata: {json.dumps(term_event)}\n\n"
                            break
                    yield ": ping\n\n"
        finally:
            await research_service.unregister_listener(job_id, listener_queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{job_id}/result", response_model=ResearchResultSchema)
def get_research_result(job_id: str, db: Session = Depends(get_db)):
    """Retrieves full normalized topic research result with evidence and citations."""
    job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research job not found")

    if is_expired(job.expires_at):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Research job results have expired and are no longer available.",
        )

    if job.status == "failed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Research job failed with error [{job.error_code}]: {job.error_message}",
        )
    if job.status not in ("completed", "completed_with_warnings") or not job.result_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Research job is still processing (current status: {job.status})",
        )

    try:
        data_dict = json.loads(job.result_data)
        return ResearchResultSchema(**data_dict)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to parse research result payload: {e}",
        )


@router.get("/{job_id}/sources", response_model=list[ResearchSourceSchema])
def list_research_sources(job_id: str, db: Session = Depends(get_db)):
    """Returns all scraped sources and their metadata for a research job."""
    job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research job not found")

    sources = db.query(ResearchSource).filter(ResearchSource.research_job_id == job_id).all()
    results = []
    for s in sources:
        extracted = json.loads(s.extracted_data) if s.extracted_data else None
        results.append(
            ResearchSourceSchema(
                id=s.id,
                source_identifier=s.source_identifier,
                title=s.title,
                original_url=s.original_url,
                final_url=s.final_url,
                canonical_url=s.canonical_url,
                domain=s.domain,
                author=s.author,
                published_at=s.published_at,
                retrieved_at=s.retrieved_at,
                search_provider=s.search_provider,
                original_rank=s.original_rank,
                search_snippet=s.search_snippet,
                scraping_status=s.scraping_status,
                extraction_method=s.extraction_method,
                robots_decision=s.robots_decision,
                http_status=s.http_status,
                extraction_error=s.extraction_error,
                extracted_data=extracted,
            )
        )
    return results


@router.get("/{job_id}/sources/{source_id}", response_model=ResearchSourceSchema)
def get_research_source_detail(job_id: str, source_id: str, db: Session = Depends(get_db)):
    """Retrieves full extraction details for a single research source (by source_identifier or id)."""
    src = (
        db.query(ResearchSource)
        .filter(
            ResearchSource.research_job_id == job_id,
            (ResearchSource.source_identifier == source_id)
            | (ResearchSource.id == (int(source_id) if source_id.isdigit() else -1)),
        )
        .first()
    )
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research source not found")

    extracted = json.loads(src.extracted_data) if src.extracted_data else None
    return ResearchSourceSchema(
        id=src.id,
        source_identifier=src.source_identifier,
        title=src.title,
        original_url=src.original_url,
        final_url=src.final_url,
        canonical_url=src.canonical_url,
        domain=src.domain,
        author=src.author,
        published_at=src.published_at,
        retrieved_at=src.retrieved_at,
        search_provider=src.search_provider,
        original_rank=src.original_rank,
        search_snippet=src.search_snippet,
        scraping_status=src.scraping_status,
        extraction_method=src.extraction_method,
        robots_decision=src.robots_decision,
        http_status=src.http_status,
        extraction_error=src.extraction_error,
        extracted_data=extracted,
    )


@router.get("/{job_id}/download/{fmt}", dependencies=[Depends(check_export_rate_limit)])
def download_research_report(job_id: str, fmt: str, db: Session = Depends(get_db)):
    """Generates and downloads the topic research report in the requested export format."""
    job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research job not found")

    if is_expired(job.expires_at):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Research job results have expired and are no longer available.",
        )

    if job.status not in ("completed", "completed_with_warnings") or not job.result_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Research job is not completed yet.")

    result = ResearchResultSchema(**json.loads(job.result_data))
    clean_fmt = fmt.lower().strip()

    if clean_fmt == "json":
        content = ResearchJsonExporter.export(result)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=websift-research-{job_id}.json"},
        )

    elif clean_fmt == "csv":
        csv_datasets = ResearchCsvExporter.export_all_datasets(result)
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, cdata in csv_datasets.items():
                zf.writestr(fname, cdata)
        return Response(
            content=zip_buf.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=websift-research-csv-{job_id}.zip"},
        )

    elif clean_fmt == "xlsx":
        content = ResearchXlsxExporter.export(result)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=websift-research-{job_id}.xlsx"},
        )

    elif clean_fmt == "pdf":
        content = ResearchPdfExporter.export(result)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=websift-research-{job_id}.pdf"},
        )

    elif clean_fmt in ("txt", "text"):
        content = ResearchTextExporter.export_txt(result)
        return Response(
            content=content,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=websift-research-{job_id}.txt"},
        )

    elif clean_fmt in ("markdown", "md"):
        content = ResearchTextExporter.export_markdown(result)
        return Response(
            content=content,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=websift-research-{job_id}.md"},
        )

    elif clean_fmt == "html":
        content = ResearchTextExporter.export_html(result)
        return Response(
            content=content,
            media_type="text/html; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=websift-research-{job_id}.html"},
        )

    elif clean_fmt == "zip":
        content = ResearchZipExporter.export(result)
        return Response(
            content=content,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=websift-research-bundle-{job_id}.zip"},
        )

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format '{fmt}'. Valid formats: json, csv, xlsx, pdf, txt, markdown, html, zip",
        )


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
def delete_research_job(job_id: str, db: Session = Depends(get_db)):
    """Deletes research job, database records, and associated temporary files."""
    deleted = research_service.delete_job(db=db, job_id=job_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research job not found")
    return {"message": f"Research job {job_id} successfully deleted."}
