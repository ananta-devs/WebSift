from app.research.schemas import ResearchResultSchema


class ResearchJsonExporter:
    @staticmethod
    def export(result: ResearchResultSchema) -> str:
        """Serializes the ResearchResultSchema to formatted JSON."""
        return result.model_dump_json(indent=2)
