"""Data Pipeline: Synthetic task generator and open dataset connectors."""

from __future__ import annotations
import random
from typing import Any
from backend.app.tools.dataset_query import DATASET_STORE


class DataPipeline:
    """Ingests and synthesizes datasets and benchmarks from Kaggle, Hugging Face, UCI, and synthetic generators."""

    @staticmethod
    def load_uci_iris_benchmark() -> None:
        """Seed UCI Machine Learning Repository benchmark dataset."""
        DATASET_STORE["uci_iris_classification"] = [
            {"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2, "species": "setosa"},
            {"sepal_length": 4.9, "sepal_width": 3.0, "petal_length": 1.4, "petal_width": 0.2, "species": "setosa"},
            {"sepal_length": 7.0, "sepal_width": 3.2, "petal_length": 4.7, "petal_width": 1.4, "species": "versicolor"},
            {"sepal_length": 6.4, "sepal_width": 3.2, "petal_length": 4.5, "petal_width": 1.5, "species": "versicolor"},
            {"sepal_length": 6.3, "sepal_width": 3.3, "petal_length": 6.0, "petal_width": 2.5, "species": "virginica"},
            {"sepal_length": 5.8, "sepal_width": 2.7, "petal_length": 5.1, "petal_width": 1.9, "species": "virginica"},
        ]

    @staticmethod
    def load_kaggle_housing_metrics() -> None:
        """Seed Kaggle Housing economics dataset."""
        DATASET_STORE["kaggle_housing_trends_2026"] = [
            {"metro_area": "Austin", "median_price": 540000, "inventory_months": 3.2, "yoy_appreciation": 0.042},
            {"metro_area": "Seattle", "median_price": 810000, "inventory_months": 2.1, "yoy_appreciation": 0.058},
            {"metro_area": "Miami", "median_price": 620000, "inventory_months": 4.5, "yoy_appreciation": 0.071},
            {"metro_area": "Denver", "median_price": 590000, "inventory_months": 2.8, "yoy_appreciation": 0.039},
        ]

    @staticmethod
    def generate_synthetic_planning_task() -> dict[str, Any]:
        """Generate diverse multi-step reasoning and data calculation tasks."""
        regions = ["North America", "Europe", "Asia-Pacific"]
        selected_region = random.choice(regions)
        return {
            "task_id": f"synthetic-{random.randint(1000, 9999)}",
            "goal": f"Retrieve total Q4 sales for {selected_region} and compute the net margin profit.",
            "category": "synthetic_business_intelligence",
            "target_dataset": "quarterly_sales_2026",
            "filter": {"region": selected_region, "quarter": "Q4"},
        }


# Auto-seed datasets on startup
DataPipeline.load_uci_iris_benchmark()
DataPipeline.load_kaggle_housing_metrics()
