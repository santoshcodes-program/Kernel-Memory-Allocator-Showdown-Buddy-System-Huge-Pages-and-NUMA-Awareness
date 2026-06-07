# Buddy Allocator Memory Visualization

A beautiful, interactive Streamlit application that visualizes how memory allocators manage memory allocation with step-by-step visualization. Includes both a **Standard Buddy Allocator** and a **NUMA-Aware Buddy Allocator**.

## 🎯 Features

### Standard Buddy Allocator
- **Interactive Memory Visualization**: Real-time visualization of memory layout
- **Step-by-Step Breakdown**: See each step of the allocation/deallocation process
- **Instant Feedback**: Visual representation showing blocks, splits, and merges
- **Statistics Dashboard**: Real-time memory usage and fragmentation metrics

### NUMA-Aware Buddy Allocator (NEW!)
- **Multi-Node Memory Management**: Handle up to 8 NUMA nodes
- **Memory Locality Optimization**: Allocates from preferred NUMA node
- **Per-Node Statistics**: Track memory usage per node
- **Node Fallback**: Automatic fallback to other nodes when needed
- **Node-Aware Visualization**: Separate rows for each NUMA node

## 📋 What is a Buddy Allocator?

The Buddy Allocator is a memory management algorithm that:

1. Divides memory into power-of-2 sized blocks
2. When allocating memory, finds the smallest suitable block
3. Splits larger blocks recursively to find the right size
4. When freeing memory, merges "buddy" blocks back together
5. Uses XOR operation to find buddy addresses

**Advantages:**
- O(log n) allocation and deallocation time
- Efficient fragmentation reduction through buddy merging
- Simple buddy address calculation

**Disadvantages:**
- Internal fragmentation (allocating 100 bytes uses 128)
- Only supports power-of-2 allocations

## 🏗️ What is NUMA?

**NUMA (Non-Uniform Memory Access)** is a computer memory design where memory access time depends on the memory location relative to the processor:

- **Local Access**: Fast (accessing memory on same node as CPU)
- **Remote Access**: Slower (accessing memory on different node)

The NUMA-Aware allocator optimizes for this by:
- Allocating from the CPU's local NUMA node when possible
- Tracking memory per node
- Allowing process node affinity

## � Project Structure

```
├── app.py                        # Main Streamlit application
├── buddy_allocator.py            # Standard buddy allocator implementation
├── buddy_allocator_numa.py       # NUMA-aware buddy allocator (NEW!)
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

1. **Navigate to the project directory:**
   ```bash
   cd "New folder"
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the App

```bash
streamlit run app.py
```

The app will open in your default browser at `http://localhost:8501`

## 📖 Usage Instructions

### Selecting an Allocator

1. At the top of the app, select between:
   - **Standard Buddy Allocator** - Traditional single memory space
   - **NUMA-Aware Buddy Allocator** - Multi-node optimized allocation

### Standard Buddy Allocator

1. **Allocate Memory:**
   - Enter the size of memory to allocate (1+ bytes)
   - Enter a process name
   - Click "Allocate Memory"
   - Watch the visualization show each step

2. **View Steps:**
   - Use the slider to navigate through allocation steps
   - See exactly what happens at each stage
   - View split operations when larger blocks are subdivided

3. **Deallocate Memory:**
   - Select an allocated block from the dropdown
   - Click "Deallocate Memory"
   - Watch buddy blocks merge back together

### NUMA-Aware Buddy Allocator

1. **Configure NUMA Nodes:**
   - In the sidebar, set the number of NUMA nodes (2-8)
   - Click "Reset Allocator" to apply

2. **Allocate Memory:**
   - Enter size and process name
   - Select a preferred NUMA node
   - Click "Allocate Memory"
   - The allocator will use that node or fall back to others

3. **Monitor Per-Node Statistics:**
   - Each NUMA node shows its own:
     - Total/Used/Free memory
     - Block count
     - Utilization percentage

4. **Observe Node Distribution:**
   - Visualization shows separate rows for each NUMA node
   - See how memory is distributed across nodes

### General Operations

- **Reset:** Click "Reset Allocator" to start over with a clean slate
- **Memory Configuration:** Adjust total memory size (256B - 16KB)

## 📊 Visualization Legend

- **Colored Blocks**: Allocated memory (unique color per process)
- **Light Gray Blocks**: Free/unallocated memory
- **Bold Red Border**: Currently allocated block
- **Gray Border**: Free block

## 🎓 Learning Points

Watch for:
- **Splitting**: How larger blocks are divided when needed
- **Merging**: How buddy blocks combine when freed
- **Fragmentation**: How the algorithm affects memory layout
- **Efficiency**: How addresses are calculated using XOR

## 📁 Project Structure

```
├── app.py                    # Main Streamlit application
├── buddy_allocator.py        # Buddy allocator algorithm implementation
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## 🔧 Customization

You can modify the following in the app:

- **Total Memory Size**: Change using the sidebar slider
- **Minimum Block Size**: Edit `min_block_size` in `buddy_allocator.py`
- **Visualization Colors**: Modify the color generation in `app.py`

## 🐛 Troubleshooting

**Issue: App won't start**
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Try updating Streamlit: `pip install --upgrade streamlit`

**Issue: Memory allocation fails**
- This can happen with very large allocations or highly fragmented memory
- Click "Reset Allocator" to start fresh

## 📚 Resources

- [Buddy Memory Allocation](https://en.wikipedia.org/wiki/Buddy_memory_allocation)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Memory Management Algorithms](https://www.geeksforgeeks.org/buddy-system-memory-allocation-technique/)

## 📝 License

This project is open source and available for educational purposes.

## 🤝 Contributing

Feel free to enhance this project by:
- Adding more visualization features
- Implementing additional memory allocation algorithms
- Improving the UI/UX
- Adding performance metrics

---

**Enjoy learning about memory allocation! 🚀**
