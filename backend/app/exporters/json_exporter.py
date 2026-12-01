from app.schemas.result import ScrapingResult


class JsonExporter:
    @staticmethod
    def export(result: ScrapingResult) -> str:
        """Serializes the ScrapingResult to a formatted JSON string."""
        return result.model_dump_json(indent=2)
