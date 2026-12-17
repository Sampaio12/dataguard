"""DataGuard - data quality validator for CSV and JSON datasets."""
__version__ = "1.0.0"
__author__ = "Marcelo Sampaio"
from .validator import validate_dataset, ValidationResult
from .schema import Schema, ColumnRule, load_schema, infer_schema
__all__ = ["validate_dataset","ValidationResult","Schema","ColumnRule","load_schema","infer_schema","__version__"]
