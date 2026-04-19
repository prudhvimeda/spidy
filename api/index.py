import sys
import os

# Add the parent directory to sys.path so 'core' and 'config' imports resolve
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the FastAPI application instance
from web_api import app
