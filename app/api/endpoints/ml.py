"""
Machine Learning prediction endpoints.
"""
from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.services.ml_service import MLService
from app.schemas.base import MessageResponse

router = APIRouter(prefix="/ml", tags=["machine-learning"])


@router.post("/predict", response_model=dict)
async def predict_direction(
    ticker: str = Query(..., description="Symbol ticker"),
    model_type: str = Query("logistic_regression", description="Model type"),
    features: List[str] = Query(["returns", "rsi", "sma_ratio", "volatility"], description="Features to use"),
    prediction_horizon: int = Query(1, ge=1, le=10, description="Prediction horizon in days"),
    confidence_threshold: float = Query(0.6, ge=0.5, le=0.95, description="Confidence threshold"),
    session: AsyncSession = Depends(get_async_session)
):
    """Predict price direction using ML model."""
    ml_service = MLService(session)
    
    try:
        prediction = await ml_service.predict_direction(
            ticker=ticker,
            model_type=model_type,
            features=features,
            prediction_horizon=prediction_horizon,
            confidence_threshold=confidence_threshold
        )
        
        return prediction
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/train", response_model=MessageResponse)
async def train_model(
    ticker: str = Query(..., description="Symbol ticker"),
    model_type: str = Query("logistic_regression", description="Model type"),
    features: List[str] = Query(["returns", "rsi", "sma_ratio", "volatility"], description="Features to use"),
    train_start: date = Query(..., description="Training start date"),
    train_end: date = Query(..., description="Training end date"),
    test_start: Optional[date] = Query(None, description="Test start date"),
    test_end: Optional[date] = Query(None, description="Test end date"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    session: AsyncSession = Depends(get_async_session)
):
    """Train ML model."""
    ml_service = MLService(session)
    
    try:
        # Start training in background
        background_tasks.add_task(
            _train_model_background,
            ticker,
            model_type,
            features,
            train_start,
            train_end,
            test_start,
            test_end,
            session
        )
        
        return MessageResponse(
            message=f"Model training started for {ticker} using {model_type}"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


async def _train_model_background(
    ticker: str,
    model_type: str,
    features: List[str],
    train_start: date,
    train_end: date,
    test_start: Optional[date],
    test_end: Optional[date],
    session: AsyncSession
):
    """Background task to train ML model."""
    try:
        ml_service = MLService(session)
        
        result = await ml_service.train_model(
            ticker=ticker,
            model_type=model_type,
            features=features,
            train_start=train_start,
            train_end=train_end,
            test_start=test_start,
            test_end=test_end
        )
        
        print(f"✅ Model training completed for {ticker}")
        print(f"📊 Accuracy: {result.get('accuracy', 0):.4f}")
        print(f"📊 Precision: {result.get('precision', 0):.4f}")
        print(f"📊 Recall: {result.get('recall', 0):.4f}")
        
    except Exception as e:
        print(f"❌ Error training model for {ticker}: {e}")


@router.get("/models/available", response_model=List[dict])
async def get_available_models():
    """Get list of available ML models."""
    return [
        {
            "name": "logistic_regression",
            "description": "Logistic Regression for binary classification",
            "type": "classification",
            "parameters": {
                "C": {"type": "float", "default": 1.0, "min": 0.01, "max": 100.0},
                "max_iter": {"type": "int", "default": 1000, "min": 100, "max": 5000}
            }
        },
        {
            "name": "random_forest",
            "description": "Random Forest for binary classification",
            "type": "classification",
            "parameters": {
                "n_estimators": {"type": "int", "default": 100, "min": 10, "max": 500},
                "max_depth": {"type": "int", "default": 10, "min": 3, "max": 50}
            }
        },
        {
            "name": "svm",
            "description": "Support Vector Machine for binary classification",
            "type": "classification",
            "parameters": {
                "C": {"type": "float", "default": 1.0, "min": 0.01, "max": 100.0},
                "kernel": {"type": "str", "default": "rbf", "options": ["linear", "rbf", "poly"]}
            }
        }
    ]


@router.get("/features/available", response_model=List[dict])
async def get_available_features():
    """Get list of available features."""
    return [
        {
            "name": "returns",
            "description": "Price returns (log returns)",
            "type": "continuous"
        },
        {
            "name": "rsi",
            "description": "Relative Strength Index",
            "type": "continuous",
            "range": [0, 100]
        },
        {
            "name": "sma_ratio",
            "description": "Price to SMA ratio",
            "type": "continuous"
        },
        {
            "name": "volatility",
            "description": "Rolling volatility",
            "type": "continuous"
        },
        {
            "name": "volume_ratio",
            "description": "Volume to average volume ratio",
            "type": "continuous"
        },
        {
            "name": "macd",
            "description": "MACD indicator",
            "type": "continuous"
        },
        {
            "name": "bollinger_position",
            "description": "Position within Bollinger Bands",
            "type": "continuous",
            "range": [0, 1]
        }
    ]


@router.get("/model/{ticker}/performance", response_model=dict)
async def get_model_performance(
    ticker: str,
    model_type: str = Query("logistic_regression", description="Model type"),
    session: AsyncSession = Depends(get_async_session)
):
    """Get model performance metrics."""
    ml_service = MLService(session)
    
    try:
        performance = await ml_service.get_model_performance(
            ticker=ticker,
            model_type=model_type
        )
        
        if not performance:
            raise HTTPException(status_code=404, detail=f"No trained model found for {ticker}")
        
        return performance
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get performance: {str(e)}")


@router.get("/predictions/{ticker}/history", response_model=List[dict])
async def get_prediction_history(
    ticker: str,
    model_type: str = Query("logistic_regression", description="Model type"),
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of predictions"),
    session: AsyncSession = Depends(get_async_session)
):
    """Get prediction history."""
    ml_service = MLService(session)
    
    try:
        history = await ml_service.get_prediction_history(
            ticker=ticker,
            model_type=model_type,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        
        return history
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get prediction history: {str(e)}")


@router.post("/evaluate", response_model=dict)
async def evaluate_model(
    ticker: str = Query(..., description="Symbol ticker"),
    model_type: str = Query("logistic_regression", description="Model type"),
    test_start: date = Query(..., description="Test start date"),
    test_end: date = Query(..., description="Test end date"),
    session: AsyncSession = Depends(get_async_session)
):
    """Evaluate model on test data."""
    ml_service = MLService(session)
    
    try:
        evaluation = await ml_service.evaluate_model(
            ticker=ticker,
            model_type=model_type,
            test_start=test_start,
            test_end=test_end
        )
        
        return evaluation
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model evaluation failed: {str(e)}")


@router.delete("/model/{ticker}", response_model=MessageResponse)
async def delete_model(
    ticker: str,
    model_type: str = Query("logistic_regression", description="Model type"),
    session: AsyncSession = Depends(get_async_session)
):
    """Delete a trained model."""
    ml_service = MLService(session)
    
    try:
        success = await ml_service.delete_model(
            ticker=ticker,
            model_type=model_type
        )
        
        if not success:
            raise HTTPException(status_code=404, detail=f"No model found for {ticker}")
        
        return MessageResponse(
            message=f"Model {model_type} for {ticker} deleted successfully"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete model: {str(e)}")
