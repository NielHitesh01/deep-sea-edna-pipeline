"""
Test script for hybrid training pipeline
"""
import torch
print("PyTorch version:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("CUDA device count:", torch.cuda.device_count())
    print("CUDA device name:", torch.cuda.get_device_name(0))

# Test basic functionality
print("\nTesting basic imports...")
try:
    from src.training.hybrid_training_pipeline import HybridTrainer, TrainingConfig
    print("✅ Successfully imported hybrid training pipeline")
    
    # Test model creation
    config = TrainingConfig(model_type="transformer", num_epochs=1, batch_size=2)
    trainer = HybridTrainer(config)
    print("✅ Successfully created HybridTrainer")
    
    # Test with minimal dummy data
    sequences = ["ATCGATCGATCG", "GCTAGCTAGCTA", "TTTTAAAAACC"]
    labels = [0, 1, 0]
    
    try:
        train_loader, val_loader, test_loader = trainer.prepare_data(sequences, labels)
        print("✅ Successfully prepared data loaders")
        print(f"   Train batches: {len(train_loader)}")
        print(f"   Val batches: {len(val_loader)}")
        print(f"   Test batches: {len(test_loader)}")
    except Exception as e:
        print(f"❌ Data preparation failed: {e}")
        
except Exception as e:
    print(f"❌ Import failed: {e}")
    import traceback
    traceback.print_exc()