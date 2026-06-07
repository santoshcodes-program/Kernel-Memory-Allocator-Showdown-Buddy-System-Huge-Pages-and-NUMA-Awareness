"""
Streamlit app for Buddy Allocator Memory Allocation Visualization
"""
import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import to_hex
import numpy as np
from buddy_allocator import BuddyAllocator
from buddy_allocator_numa import NUMAAwareBuddyAllocator
from buddy_allocator_hugepage import BuddyAllocatorHugePage
from buddy_allocator_numa_hugepage import NUMAAwareBuddyAllocatorHugePage
import colorsys

# Page configuration
st.set_page_config(
    page_title="Buddy Allocator Visualizer",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("Brain Memory Visualization")
st.markdown("---")

# Allocator type selector at the very top
allocator_type = st.radio(
    "Select Allocator Type:",
    [
        "Standard Buddy Allocator",
        "Buddy Allocator + Huge Page",
        "NUMA-Aware Buddy Allocator",
        "NUMA-Aware + Huge Page"
    ],
    horizontal=True,
    key="allocator_type"
)

# Initialize session state
if 'allocator_type' not in st.session_state:
    st.session_state.allocator_type = allocator_type
    
# Reset allocator if type changed
if 'current_allocator_type' not in st.session_state or st.session_state.current_allocator_type != allocator_type:
    st.session_state.current_allocator_type = allocator_type
    if allocator_type == "Standard Buddy Allocator":
        st.session_state.allocator = BuddyAllocator(total_memory=2048)
    elif allocator_type == "Buddy Allocator + Huge Page":
        st.session_state.allocator = BuddyAllocatorHugePage(total_memory=2048)
    elif allocator_type == "NUMA-Aware Buddy Allocator":
        st.session_state.allocator = NUMAAwareBuddyAllocator(total_memory=2048, num_numa_nodes=4)
    else:  # NUMA-Aware + Huge Page
        st.session_state.allocator = NUMAAwareBuddyAllocatorHugePage(total_memory=2048, num_numa_nodes=4)
    st.session_state.allocation_history = []
    st.session_state.current_step = 0
    st.session_state.show_steps = False

if 'allocator' not in st.session_state:
    st.session_state.allocator = BuddyAllocator(total_memory=2048)
    st.session_state.allocation_history = []
    st.session_state.current_step = 0
    st.session_state.show_steps = False

# Sidebar controls
st.sidebar.header("⚙️ Controls")

# Memory configuration
total_memory = st.sidebar.number_input(
    "Total Memory (bytes):",
    min_value=256,
    max_value=16384,
    value=2048,
    step=256
)

# Check if allocator has NUMA support
has_numa = "NUMA" in allocator_type
has_hugepage = "Huge Page" in allocator_type

# Huge page threshold (only show for huge page allocators)
huge_page_threshold = 512
if has_hugepage:
    huge_page_threshold = st.sidebar.slider(
        "Huge Page Threshold (bytes):",
        min_value=64,
        max_value=1024,
        value=512,
        step=64
    )

# NUMA-specific options
num_numa_nodes = 1
if has_numa:
    num_numa_nodes = st.sidebar.slider(
        "Number of NUMA Nodes:",
        min_value=2,
        max_value=8,
        value=4,
        step=1
    )

if st.sidebar.button("Reset Allocator", key="reset_btn"):
    if allocator_type == "Standard Buddy Allocator":
        st.session_state.allocator = BuddyAllocator(total_memory=total_memory)
    elif allocator_type == "Buddy Allocator + Huge Page":
        st.session_state.allocator = BuddyAllocatorHugePage(total_memory=total_memory, huge_page_threshold=huge_page_threshold)
    elif allocator_type == "NUMA-Aware Buddy Allocator":
        st.session_state.allocator = NUMAAwareBuddyAllocator(total_memory=total_memory, num_numa_nodes=num_numa_nodes)
    else:  # NUMA-Aware + Huge Page
        st.session_state.allocator = NUMAAwareBuddyAllocatorHugePage(total_memory=total_memory, num_numa_nodes=num_numa_nodes, huge_page_threshold=huge_page_threshold)
    st.session_state.allocation_history = []
    st.session_state.current_step = 0
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.header("Allocation Controls")

# Allocation input
col1, col2 = st.sidebar.columns(2)
with col1:
    allocation_size = st.number_input(
        "Size to allocate (bytes):",
        min_value=1,
        max_value=total_memory,
        value=256,
        step=1
    )

with col2:
    process_name = st.text_input("Process name:", value="Process")

# NUMA node selection for NUMA allocators
preferred_numa_node = 0
if has_numa:
    preferred_numa_node = st.sidebar.slider(
        "Preferred NUMA Node:",
        min_value=0,
        max_value=num_numa_nodes - 1,
        value=0,
        step=1
    )

if st.sidebar.button("Allocate Memory", key="allocate_btn"):
    if allocator_type in ["Standard Buddy Allocator", "Buddy Allocator + Huge Page"]:
        address, steps = st.session_state.allocator.allocate(allocation_size, process_name)
    else:
        address, steps = st.session_state.allocator.allocate(allocation_size, process_name, preferred_numa_node)
    
    st.session_state.allocation_history.append({
        "type": "allocation",
        "address": address,
        "size": allocation_size,
        "process": process_name,
        "steps": steps
    })
    st.session_state.current_step = len(steps) - 1
    st.session_state.show_steps = True
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.header("Deallocation")

# Get allocated blocks for deallocation
allocated_addresses = []
allocated_info = {}

for block in st.session_state.allocator.get_visualization_data():
    if block.allocated:
        if allocator_type == "NUMA-Aware Buddy Allocator":
            label = f"Address {block.start}: {block.process_id} ({block.size}B, Node {block.numa_node})"
        else:
            label = f"Address {block.start}: {block.process_id} ({block.size} bytes)"
        allocated_addresses.append(block.start)
        allocated_info[label] = block.start

if allocated_addresses:
    selected_block = st.sidebar.selectbox(
        "Select block to deallocate:",
        options=allocated_info.keys()
    )
    
    if st.sidebar.button("Deallocate Memory", key="deallocate_btn"):
        address = allocated_info[selected_block]
        steps = st.session_state.allocator.deallocate(address)
        st.session_state.allocation_history.append({
            "type": "deallocation",
            "address": address,
            "steps": steps
        })
        st.session_state.current_step = len(steps) - 1
        st.session_state.show_steps = True
        st.rerun()
else:
    st.sidebar.info("No allocated blocks to deallocate")

# Main visualization area
st.header("📈 Memory Layout Visualization")

# Create visualization
def generate_color(seed: int) -> tuple:
    """Generate consistent color for process"""
    np.random.seed(seed % (2**31))
    hue = np.random.random()
    saturation = 0.7
    value = 0.9
    rgb = colorsys.hsv_to_rgb(hue, saturation, value)
    return rgb


# Main visualization area
st.header("Memory Layout Visualization")

# Create visualization
def generate_color(seed: int) -> tuple:
    """Generate consistent color for process"""
    np.random.seed(seed % (2**31))
    hue = np.random.random()
    saturation = 0.7
    value = 0.9
    rgb = colorsys.hsv_to_rgb(hue, saturation, value)
    return rgb


def draw_memory_layout(allocator, title="Current Memory State", allocator_type="standard"):
    """Draw memory layout visualization"""
    blocks = allocator.get_visualization_data()
    
    if allocator_type == "numa":
        # For NUMA, show each node as a separate row
        num_nodes = allocator.num_numa_nodes
        fig, ax = plt.subplots(figsize=(14, 4 + num_nodes))
        
        process_colors = {}
        color_idx = 0
        
        for node in range(num_nodes):
            node_blocks = [b for b in blocks if b.numa_node == node]
            y_pos = (num_nodes - node - 1) * 60
            max_row_height = 50
            
            for block in node_blocks:
                if block.process_id and block.process_id not in process_colors:
                    color = generate_color(color_idx)
                    process_colors[block.process_id] = color
                    color_idx += 1
                
                if block.allocated:
                    color = process_colors.get(block.process_id, (0.5, 0.5, 0.5))
                    edge_color = 'darkred'
                    edge_width = 2
                    alpha = 0.8
                else:
                    color = (0.9, 0.9, 0.9)
                    edge_color = 'gray'
                    edge_width = 1
                    alpha = 0.6
                
                x = block.start % allocator.memory_per_node
                width = block.size
                
                rect = patches.Rectangle(
                    (x, y_pos), width, max_row_height,
                    linewidth=edge_width,
                    edgecolor=edge_color,
                    facecolor=color,
                    alpha=alpha
                )
                ax.add_patch(rect)
                
                text_color = 'black' if block.allocated else 'gray'
                label = f"{block.process_id or 'Free'}\n{block.size}B"
                
                if width > 100:
                    ax.text(
                        x + width / 2, y_pos + max_row_height / 2,
                        label,
                        ha='center', va='center',
                        fontsize=8,
                        fontweight='bold' if block.allocated else 'normal',
                        color=text_color
                    )
                
                ax.text(
                    x + width / 2, y_pos + max_row_height + 3,
                    f"{block.size}",
                    ha='center', va='bottom',
                    fontsize=7,
                    color='black'
                )
            
            # Node label
            ax.text(
                -50, y_pos + max_row_height / 2,
                f"Node {node}",
                ha='right', va='center',
                fontsize=10,
                fontweight='bold'
            )
        
        ax.set_xlim(-80, allocator.memory_per_node + 50)
        ax.set_ylim(-20, num_nodes * 60 + 20)
        ax.set_aspect('auto')
        ax.axis('off')
        
    else:
        # Standard buddy allocator visualization
        fig, ax = plt.subplots(figsize=(14, 6))
        
        process_colors = {}
        color_idx = 0
        
        y_pos = 0
        max_row_height = 60
        
        for block in blocks:
            if block.process_id and block.process_id not in process_colors:
                color = generate_color(color_idx)
                process_colors[block.process_id] = color
                color_idx += 1
            
            if block.allocated:
                color = process_colors.get(block.process_id, (0.5, 0.5, 0.5))
                edge_color = 'darkred'
                edge_width = 2
                alpha = 0.8
            else:
                color = (0.9, 0.9, 0.9)
                edge_color = 'gray'
                edge_width = 1
                alpha = 0.6
            
            x = block.start
            width = block.size
            
            rect = patches.Rectangle(
                (x, y_pos), width, max_row_height,
                linewidth=edge_width,
                edgecolor=edge_color,
                facecolor=color,
                alpha=alpha
            )
            ax.add_patch(rect)
            
            text_color = 'black' if block.allocated else 'gray'
            label = f"{block.process_id or 'Free'}\n{block.size}B"
            
            if width > 100:
                ax.text(
                    x + width / 2, y_pos + max_row_height / 2,
                    label,
                    ha='center', va='center',
                    fontsize=9,
                    fontweight='bold' if block.allocated else 'normal',
                    color=text_color
                )
            
            ax.text(
                x + width / 2, y_pos + max_row_height + 5,
                f"{block.size}",
                ha='center', va='bottom',
                fontsize=8,
                color='black'
            )
            
            ax.text(
                x, y_pos - 10,
                f"{block.start}",
                ha='left', va='top',
                fontsize=7,
                color='gray'
            )
        
        ax.set_xlim(-100, allocator.total_memory + 100)
        ax.set_ylim(-100, max_row_height + 100)
        ax.set_aspect('equal')
        ax.axis('off')
    
    fig.suptitle(title, fontsize=16, fontweight='bold')
    
    used_memory = sum(b.size for b in blocks if b.allocated)
    free_memory = allocator.total_memory - used_memory
    info_text = f"Total: {allocator.total_memory}B | Used: {used_memory}B | Free: {free_memory}B | Blocks: {len(blocks)}"
    fig.text(0.5, 0.02, info_text, ha='center', fontsize=10)
    
    plt.subplots_adjust(bottom=0.1)
    return fig


# Display current memory state
col1, col2 = st.columns([3, 1])

with col1:
    alloc_type = "numa" if has_numa else "standard"
    fig = draw_memory_layout(st.session_state.allocator, "Current Memory State", alloc_type)
    st.pyplot(fig)
    plt.close(fig)

# Statistics panel
with col2:
    st.subheader("Statistics")
    blocks = st.session_state.allocator.get_visualization_data()
    
    if has_numa:
        # Show per-node statistics
        numa_stats = st.session_state.allocator.get_numa_node_stats()
        
        for node_id, stats in numa_stats.items():
            with st.expander(f"NUMA Node {node_id}", expanded=(node_id == 0)):
                col_a, col_b = st.columns(2)
                with col_a:
                    st.metric("Total", f"{stats['total']} B")
                    st.metric("Used", f"{stats['used']} B")
                with col_b:
                    st.metric("Free", f"{stats['free']} B")
                    st.metric("Blocks", stats['block_count'])
                
                utilization = (stats['used'] / stats['total']) * 100 if stats['total'] > 0 else 0
                st.progress(utilization / 100, text=f"Util: {utilization:.1f}%")
    else:
        # Show overall statistics for standard allocator
        total_used = sum(b.size for b in blocks if b.allocated)
        total_free = st.session_state.allocator.total_memory - total_used
        num_blocks = len(blocks)
        num_allocated = len([b for b in blocks if b.allocated])
        
        st.metric("Total Memory", f"{st.session_state.allocator.total_memory} B")
        st.metric("Used Memory", f"{total_used} B")
        st.metric("Free Memory", f"{total_free} B")
        st.metric("Total Blocks", num_blocks)
        st.metric("Allocated Blocks", num_allocated)
        
        utilization = (total_used / st.session_state.allocator.total_memory) * 100
        st.progress(utilization / 100, text=f"Utilization: {utilization:.1f}%")

# Step-by-step visualization
st.markdown("---")
st.header("🎬 Step-by-Step Visualization")

if st.session_state.allocation_history:
    # Select which operation to view
    operation_labels = []
    for i, hist in enumerate(st.session_state.allocation_history):
        if hist["type"] == "allocation":
            label = f"Op {i+1}: Allocate {hist['size']}B for {hist['process']}"
        else:
            label = f"Op {i+1}: Deallocate from {hist['address']}"
        operation_labels.append(label)
    
    selected_op_idx = st.selectbox(
        "Select operation:",
        range(len(operation_labels)),
        format_func=lambda x: operation_labels[x]
    )
    
    selected_op = st.session_state.allocation_history[selected_op_idx]
    steps = selected_op["steps"]
    
    # Slider for step selection
    current_step = st.slider(
        "Step",
        min_value=0,
        max_value=len(steps) - 1,
        value=min(st.session_state.current_step, len(steps) - 1),
        step=1
    )
    
    # Display step information
    st.subheader(f"Step {current_step + 1} of {len(steps)}")
    
    step_info = steps[current_step]
    
    # Display step details in columns
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info(f"**Action:** {step_info.get('action', 'N/A').upper()}")
    
    with col2:
        if 'size' in step_info:
            st.success(f"**Size:** {step_info['size']} bytes")
    
    with col3:
        if 'address' in step_info:
            st.warning(f"**Address:** {step_info['address']}")
    
    # Message
    st.markdown(f"> {step_info.get('message', 'Operation in progress')}")
    
    # Show all steps as timeline
    st.subheader("📋 All Steps")
    for idx, step in enumerate(steps):
        status_symbol = "✅" if step.get('action') == 'success' else \
                       "❌" if step.get('action') == 'failure' else \
                       "📍" if step.get('action') == 'request' else \
                       "🔀" if step.get('action') == 'split' else \
                       "🔗" if step.get('action') == 'merge' else \
                       "📤"
        
        marker = "→" if idx == current_step else " "
        st.text(f"{marker} {status_symbol} [{idx + 1}] {step.get('message', 'Step')}")

else:
    st.info("No operations performed yet. Use the controls on the left to allocate or deallocate memory.")

# Information section
st.markdown("---")
with st.expander("About the Allocators"):
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Standard Buddy Allocator")
        st.markdown("""
        **Memory Division:** Recursively divides memory into power-of-2 blocks
        
        **Allocation:** Finds smallest suitable block, splits larger ones as needed
        
        **Deallocation:** Merges buddy blocks to reduce fragmentation
        
        **Advantages:**
        - Fast O(log n) operations  
        - Efficient buddy merging
        - Simple address calculation (XOR)
        
        **Disadvantages:**
        - Internal fragmentation
        - Only power-of-2 sizes
        """)
    
    with col2:
        st.subheader("NUMA-Aware Buddy Allocator")
        st.markdown("""
        **Memory Layout:** Separate memory nodes with independent buddy allocators
        
        **Allocation:** 
        - Prefers allocating from local NUMA node
        - Falls back to other nodes if needed
        
        **Deallocation:** Merges within same NUMA node only
        
        **Advantages:**
        - Optimizes memory locality
        - Reduces latency in NUMA systems
        - Per-node statistics tracking
        - Respects process node affinity
        
        **Disadvantages:**
        - More complex management
        - Potential memory imbalance
        """)

with st.expander("Usage Instructions"):
    st.markdown("""
    1. **Select Allocator**: Choose between Standard or NUMA-Aware at the top
    
    2. **Configure Memory**:
       - Set total memory size
       - For NUMA: Set number of nodes (2-8)
    
    3. **Allocate Memory**:
       - Enter size and process name
       - For NUMA: Select preferred NUMA node
       - Watch the step-by-step breakdown
    
    4. **Deallocate Memory**:
       - Select allocated block
       - Click deallocate
       - See buddy merging in action
    
    5. **Observe**:
       - Monitor memory utilization
       - Track fragmentation
       - See NUMA node distribution (NUMA mode)
    """)
