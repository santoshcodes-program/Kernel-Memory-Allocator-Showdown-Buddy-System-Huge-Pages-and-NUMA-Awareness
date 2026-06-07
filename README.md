# Kernel Memory Allocator Showdown: Buddy System, Huge Pages, and NUMA Awareness

## Project Overview

This project is a comprehensive benchmarking and analysis framework for evaluating advanced memory allocation strategies in modern multi-core systems. It implements and compares four distinct memory allocator variants, isolating the independent and cumulative impact of key optimization techniques.

## Key Features

### Four Memory Allocator Variants

1. **Vanilla Buddy Allocator** (`buddy.c`)
   - Classic buddy system memory allocation
   - Baseline for performance comparison

2. **Buddy + Huge Pages** (`buddy_huge.c`)
   - Extends buddy allocator with huge page (2MB) support
   - Reduces TLB pressure and improves cache locality
   - Measures latency improvements from reduced page table lookups

3. **Buddy + NUMA-Aware** (`buddy_numa.c`)
   - Implements NUMA-local allocation
   - Optimizes memory placement for multi-socket systems
   - Minimizes remote memory access latency

4. **Buddy + Huge Pages + NUMA-Aware** (`buddy_huge_numa.c`)
   - Fully integrated optimization with both huge pages and NUMA awareness
   - Validates cumulative benefits of combined techniques

### Benchmarking Framework

- **Fragmentation Analysis**: Measures internal/external fragmentation across allocators
- **Allocation Latency**: Profiles allocation and deallocation performance
- **Cache Locality**: Analyzes performance impact of memory placement
- **Synthetic Workloads**: Tests realistic allocation patterns

## Project Structure

```
Kernel-Memory-Allocator-Showdown/
├── code/
│   ├── buddy.c                      # Vanilla buddy allocator
│   ├── buddy_huge.c                 # Buddy + huge pages
│   ├── buddy_numa.c                 # Buddy + NUMA-aware
│   ├── buddy_huge_numa.c            # Buddy + huge pages + NUMA-aware
│   └── benchmark.c                  # Benchmarking framework
├── py_wrapper_app/
│   ├── app.py                       # Streamlit app entry point
│   ├── buddy_allocator.py           # Python wrapper for vanilla buddy
│   ├── buddy_allocator_hugepage.py  # Python wrapper for huge page variant
│   ├── buddy_allocator_numa.py      # Python wrapper for NUMA variant
│   ├── buddy_allocator_numa_hugepage.py  # Python wrapper for combined variant
│   ├── test_app.py                  # Test suite
│   ├── requirements.txt             # Python dependencies
│   └── README.md                    # App documentation
└── README.md                        # This file
```

## Performance Metrics

### Expected Improvements

- **NUMA Optimization**: 15-25% latency reduction for remote memory access
- **Huge Page Support**: 10-20% improvement in TLB-sensitive workloads
- **Combined Approach**: Cumulative benefits demonstrate 20-40% overall latency reduction

### Fragmentation Characteristics

- Analyzes how each variant handles memory fragmentation under various allocation patterns
- Measures effective memory utilization across workload types

## Building the C Code

### Prerequisites
- GCC or Clang compiler
- NUMA development libraries (libnuma-dev on Linux)
- Huge page support enabled in kernel

### Compilation

```bash
cd code
gcc -o benchmark_vanilla buddy.c benchmark.c -lm
gcc -o benchmark_huge buddy_huge.c benchmark.c -lm
gcc -o benchmark_numa buddy_numa.c benchmark.c -lnuma
gcc -o benchmark_combined buddy_huge_numa.c benchmark.c -lnuma
```

## Running the Python Wrapper App

### Prerequisites
- Python 3.8+
- Streamlit
- Required libraries in requirements.txt

### Installation

```bash
cd py_wrapper_app
pip install -r requirements.txt
```

### Running the Application

```bash
streamlit run app.py
```

The web interface provides:
- Real-time benchmarking visualization
- Performance comparison across allocator variants
- Fragmentation analysis charts
- Customizable workload parameters

## Testing

```bash
cd py_wrapper_app
python test_app.py
```

## Research Highlights

### Key Findings

1. **NUMA Locality Benefit**: Local allocation consistently outperforms remote access, with gains proportional to working set size
2. **TLB Pressure Reduction**: Huge pages demonstrate measurable improvements in cache-sensitive scenarios
3. **Cumulative Effects**: The combined allocator validates that both techniques work synergistically
4. **Trade-offs**: Analysis of memory overhead vs. performance gains across different allocation patterns

### Workload Analysis

The benchmarking suite includes:
- Sequential allocation patterns
- Random allocation/deallocation cycles
- Long-lived vs. short-lived object patterns
- NUMA-sensitive workloads

## Author Information

**Year**: 2026

## License

This project is provided for educational and research purposes.

---

For detailed implementation notes and experimental results, refer to the individual component READMEs.
