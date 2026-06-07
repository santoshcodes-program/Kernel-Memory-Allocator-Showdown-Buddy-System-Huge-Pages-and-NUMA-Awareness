import streamlit as st

st.set_page_config(page_title="Test", layout="wide")

st.title("Test Buddy Allocator")
st.write("If you can see this, Streamlit is working!")

# Test import
try:
    from buddy_allocator import BuddyAllocator
    st.success("Buddy allocator imported successfully!")
    
    # Test basic functionality
    allocator = BuddyAllocator(2048)
    address, steps = allocator.allocate(256, "Test")
    
    st.info(f"Allocated 256 bytes at address {address}")
    st.write(f"Steps taken: {len(steps)}")
    
    for step in steps:
        st.write(f"- {step['message']}")
        
except Exception as e:
    st.error(f"Error: {e}")
    import traceback
    st.error(traceback.format_exc())
