#!/usr/bin/env python3
"""
Simple Ngrok Tunnel Setup for Deep-Sea eDNA Pipeline
Creates public URL for Jupyter server access from Google Colab
"""

import subprocess
import sys
import time

def setup_ngrok_tunnel():
    """Setup ngrok tunnel for external access"""
    print("🌐 Setting up Ngrok Tunnel for eDNA Pipeline")
    print("=" * 50)
    
    # Install pyngrok if not already installed
    try:
        import pyngrok
        print("✅ Pyngrok already installed")
    except ImportError:
        print("📦 Installing pyngrok...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyngrok"], check=True)
        import pyngrok
        print("✅ Pyngrok installed successfully")
    
    from pyngrok import ngrok
    
    try:
        # Create tunnel to Jupyter server
        print("🚇 Creating tunnel to localhost:8888...")
        public_url = ngrok.connect(8888)
        
        print("\n" + "="*60)
        print("🎉 SUCCESS! Your eDNA Pipeline is now accessible globally!")
        print("="*60)
        print(f"🌐 Public URL: {public_url}")
        print("🔑 Password: edna2025")
        print("="*60)
        
        print("\n📋 How to use from Google Colab:")
        print("1. Copy the public URL above")
        print("2. Open the URL in a new browser tab")
        print("3. Enter password: edna2025")
        print("4. Open 'eDNA_Pipeline_Starter.ipynb'")
        print("5. Start analyzing your marine eDNA data!")
        
        print("\n⚠️  Important Notes:")
        print("• Keep this script running to maintain the tunnel")
        print("• The public URL is temporary and will change each time")
        print("• For production use, consider dedicated hosting")
        
        print("\n🛑 Press Ctrl+C to stop the tunnel")
        
        # Keep the tunnel alive
        try:
            while True:
                time.sleep(60)  # Check every minute
                tunnels = ngrok.get_tunnels()
                if not tunnels:
                    print("⚠️  Tunnel disconnected, reconnecting...")
                    public_url = ngrok.connect(8888)
                    print(f"🔄 New public URL: {public_url}")
                
        except KeyboardInterrupt:
            print("\n🛑 Stopping tunnel...")
            ngrok.disconnect(public_url)
            print("✅ Tunnel stopped successfully")
    
    except Exception as e:
        print(f"❌ Error setting up tunnel: {e}")
        print("💡 Make sure Jupyter server is running on port 8888")
        print("💡 Try running: python setup_jupyter.py")

if __name__ == "__main__":
    setup_ngrok_tunnel()