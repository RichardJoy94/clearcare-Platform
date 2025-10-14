## validation_service.py

from typing import Dict, Any

class ValidationService:
    """Handles data validation logic for the application."""

    def validate_data(self, data: Dict[str, Any]) -> bool:
        """Validates the provided data.

        Args:
            data (Dict[str, Any]): The data to validate.

        Returns:
            bool: True if the data is valid, False otherwise.
        """
        # Example validation logic
        if not isinstance(data, dict):
            return False
        
        # Check for required fields
        required_fields = ['field1', 'field2', 'field3']
        for field in required_fields:
            if field not in data:
                return False
            
            # Additional validation rules can be added here
            if not self.is_valid_field(data[field]):
                return False
        
        return True

    def is_valid_field(self, field_value: Any) -> bool:
        """Checks if a field value is valid.

        Args:
            field_value (Any): The value of the field to check.

        Returns:
            bool: True if the field value is valid, False otherwise.
        """
        # Example validation logic for a field
        if isinstance(field_value, str) and len(field_value) > 0:
            return True
        return False
