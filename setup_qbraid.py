"""
qBraid Setup Script
===================
Run this to configure your qBraid API key and test the connection.
"""

import os

def setup_qbraid():
    print("🔧 qBraid Lab Setup")
    print("=" * 50)
    
    # Check if API key is already set
    if 'QBRAID_API_KEY' in os.environ:
        print("✓ QBRAID_API_KEY found in environment")
    else:
        api_key = input("\nEnter your qBraid API key: ").strip()
        os.environ['QBRAID_API_KEY'] = api_key
        print("✓ API key set")
    
    # Test connection
    try:
        from qbraid.runtime import QbraidProvider
        
        print("\n🔌 Testing connection to qBraid...")
        provider = QbraidProvider()
        devices = provider.get_devices()
        
        print(f"✓ Connected successfully!")
        print(f"\n📱 Available devices ({len(devices)}):")
        for i, device in enumerate(devices, 1):
            print(f"  {i}. {device.id}")
            
        return provider
        
    except Exception as e:
        print(f"\n❌ Connection failed: {e}")
        print("\nTroubleshooting:")
        print("  1. Check your API key is correct")
        print("  2. Install qbraid: pip install qbraid")
        print("  3. Check internet connection")
        return None

if __name__ == "__main__":
    provider = setup_qbraid()
    
    if provider:
        print("\n✅ Setup complete! You can now run your notebook.")
        print("\nTo use in your notebook, add at the top:")
        print("  import os")
        print("  os.environ['QBRAID_API_KEY'] = 'your_key_here'")
