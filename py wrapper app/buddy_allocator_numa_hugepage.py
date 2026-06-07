"""
NUMA-Aware Buddy Allocator with Huge Page Support
"""
from dataclasses import dataclass
from typing import Optional, List, Tuple
import math


@dataclass
class Block:
    """Represents a memory block"""
    start: int
    size: int
    allocated: bool
    process_id: Optional[str] = None
    numa_node: int = 0
    is_huge_page: bool = False

    def end(self) -> int:
        return self.start + self.size


class NUMAAwareBuddyAllocatorHugePage:
    """NUMA-Aware Buddy Allocator with Huge Page support"""

    def __init__(self, total_memory: int, num_numa_nodes: int = 4, huge_page_threshold: int = 512):
        """
        Initialize NUMA-aware buddy allocator with huge page support
        
        Args:
            total_memory: Total memory size (must be power of 2)
            num_numa_nodes: Number of NUMA nodes available
            huge_page_threshold: Minimum size to qualify as huge page
        """
        # Find nearest power of 2
        self.total_memory = 2 ** math.ceil(math.log2(total_memory))
        self.num_numa_nodes = num_numa_nodes
        self.min_block_size = 1
        self.huge_page_threshold = huge_page_threshold
        
        # Memory per NUMA node
        self.memory_per_node = self.total_memory // num_numa_nodes
        
        # Free lists for each NUMA node and each power of 2 size
        self.free_lists = {}
        self._setup_free_lists()
        
        # Track all blocks for visualization
        self.blocks: List[Block] = []
        self._initialize_numa_blocks()
        
        self.allocation_steps: List[dict] = []
        self.process_counter = 0
        self.process_node_affinity = {}

    def _setup_free_lists(self):
        """Initialize free lists for all power-of-2 sizes and NUMA nodes"""
        for node in range(self.num_numa_nodes):
            self.free_lists[node] = {}
            size = self.min_block_size
            while size <= self.memory_per_node:
                self.free_lists[node][size] = []
                size *= 2

    def _initialize_numa_blocks(self):
        """Initialize memory blocks for each NUMA node"""
        self.blocks = []
        for node in range(self.num_numa_nodes):
            start_addr = node * self.memory_per_node
            block = Block(
                start=start_addr,
                size=self.memory_per_node,
                allocated=False,
                numa_node=node
            )
            self.blocks.append(block)

    def _get_power_of_2(self, size: int) -> int:
        """Get next power of 2 greater than or equal to size"""
        return 2 ** math.ceil(math.log2(size))

    def allocate(self, size: int, process_name: str = None, preferred_node: Optional[int] = None) -> Tuple[Optional[int], List[dict]]:
        """
        Allocate memory using NUMA-aware buddy allocator with huge page support
        
        Args:
            size: Size to allocate
            process_name: Name of process requesting memory
            preferred_node: Preferred NUMA node (0 to num_numa_nodes-1), or None for local node
            
        Returns:
            (allocated_address, steps_taken)
        """
        if process_name is None:
            self.process_counter += 1
            process_name = f"Process_{self.process_counter}"

        # Check if this will be a huge page
        is_huge_page = size >= self.huge_page_threshold

        # Determine preferred node
        if preferred_node is None:
            preferred_node = self.process_counter % self.num_numa_nodes
        
        # Store node affinity
        self.process_node_affinity[process_name] = preferred_node

        # Convert to power of 2
        size = self._get_power_of_2(size)

        steps = []
        page_type = "HUGE PAGE" if is_huge_page else "REGULAR PAGE"
        steps.append({
            "action": "request",
            "size": size,
            "process": process_name,
            "numa_node": preferred_node,
            "page_type": page_type,
            "message": f"{process_name} requested {size} bytes from NUMA node {preferred_node} [{page_type}]"
        })

        # Try to allocate from preferred node first
        address = self._find_and_allocate(size, process_name, preferred_node, is_huge_page, steps)
        
        # If not available in preferred node, try other nodes
        if address is None:
            steps.append({
                "action": "node_fallback",
                "process": process_name,
                "message": f"Preferred node {preferred_node} full, trying other nodes"
            })
            
            for node in range(self.num_numa_nodes):
                if node != preferred_node:
                    address = self._find_and_allocate(size, process_name, node, is_huge_page, steps)
                    if address is not None:
                        break

        if address is not None:
            steps.append({
                "action": "success",
                "address": address,
                "size": size,
                "process": process_name,
                "page_type": page_type,
                "message": f"Successfully allocated {size} bytes at address {address} [{page_type}]"
            })
        else:
            steps.append({
                "action": "failure",
                "process": process_name,
                "message": f"Failed to allocate {size} bytes - insufficient memory in all NUMA nodes"
            })

        self.allocation_steps = steps
        return address, steps

    def _find_and_allocate(self, size: int, process_name: str, numa_node: int, is_huge_page: bool, steps: list) -> Optional[int]:
        """Find and allocate memory within a specific NUMA node"""
        # Check if we have a free block of this size in this node
        free_blocks = [b for b in self.blocks 
                      if not b.allocated and b.size == size and b.numa_node == numa_node]
        
        if free_blocks:
            block = free_blocks[0]
            address = block.start
            block.allocated = True
            block.process_id = process_name
            block.is_huge_page = is_huge_page
            
            steps.append({
                "action": "allocate_block",
                "address": address,
                "size": size,
                "process": process_name,
                "numa_node": numa_node,
                "is_huge_page": is_huge_page,
                "message": f"Allocated block at {address} (size {size}) from NUMA node {numa_node} {'(HUGE PAGE)' if is_huge_page else ''}"
            })
            return address

        # Need to find a larger block to split in this node
        larger_size = size * 2
        if larger_size > self.memory_per_node:
            return None

        # Recursively find a larger block in this node
        larger_block = self._find_block_to_split(larger_size, numa_node)
        
        if larger_block is None:
            return None

        # Split the block until we get to the size we need
        self._split_block(larger_block, size, steps, numa_node)
        
        # Try allocation again
        return self._find_and_allocate(size, process_name, numa_node, is_huge_page, steps)
    
    def _find_block_to_split(self, size: int, numa_node: int) -> Optional[Block]:
        """Find a free block of given size or larger within a NUMA node"""
        # Look for exact size first
        for block in self.blocks:
            if not block.allocated and block.size == size and block.numa_node == numa_node:
                return block
        
        # Look for larger sizes
        larger_size = size * 2
        
        while larger_size <= self.memory_per_node:
            for block in self.blocks:
                if (not block.allocated and block.size == larger_size and 
                    block.numa_node == numa_node):
                    # Need to split this down
                    temp_size = larger_size
                    current_block = block
                    
                    while temp_size > size:
                        self._split_block(current_block, size, [], numa_node)
                        temp_size = temp_size // 2
                        # Find the newly created block
                        current_block = next((b for b in self.blocks 
                                            if b.start == current_block.start and 
                                            b.size == temp_size and 
                                            not b.allocated and
                                            b.numa_node == numa_node), None)
                        if current_block is None:
                            return None
                    
                    return current_block
            
            larger_size *= 2
        
        return None

    def _split_block(self, block: Block, buddy_size: int, steps: list, numa_node: int):
        """Split a block into two buddies within the same NUMA node"""
        if block.size <= buddy_size:
            return

        # Remove the original block
        self.blocks.remove(block)

        # Create two buddy blocks in the same NUMA node
        buddy1 = Block(start=block.start, size=block.size // 2, 
                      allocated=False, numa_node=numa_node)
        buddy2 = Block(start=block.start + block.size // 2, 
                      size=block.size // 2, allocated=False, numa_node=numa_node)

        self.blocks.append(buddy1)
        self.blocks.append(buddy2)
        self.blocks.sort(key=lambda b: b.start)

        if steps is not None and len(steps) >= 0:
            steps.append({
                "action": "split",
                "original_size": block.size,
                "new_size": buddy1.size,
                "address": block.start,
                "numa_node": numa_node,
                "message": f"Split block at {block.start} (size {block.size}) within NUMA node {numa_node}"
            })

    def deallocate(self, address: int) -> List[dict]:
        """
        Deallocate memory at given address
        
        Args:
            address: Memory address to deallocate
            
        Returns:
            Steps taken during deallocation
        """
        steps = []

        # Find the block
        block = None
        for b in self.blocks:
            if b.start == address and b.allocated:
                block = b
                break

        if block is None:
            steps.append({
                "action": "error",
                "message": f"No allocated block found at address {address}"
            })
            return steps

        process_name = block.process_id
        size = block.size
        numa_node = block.numa_node
        is_huge_page = block.is_huge_page

        steps.append({
            "action": "deallocate",
            "address": address,
            "size": size,
            "process": process_name,
            "numa_node": numa_node,
            "is_huge_page": is_huge_page,
            "message": f"Deallocating {size} bytes from {process_name} (NUMA node {numa_node}) {'(HUGE PAGE)' if is_huge_page else ''}"
        })

        block.allocated = False
        block.process_id = None

        # Try to merge buddies within the same node
        self._merge_buddies(address, size, numa_node, steps)

        self.allocation_steps = steps
        return steps

    def _merge_buddies(self, start_address: int, size: int, numa_node: int, steps: list):
        """Recursively merge buddy blocks within the same NUMA node"""
        if size >= self.memory_per_node:
            return

        # Calculate buddy address using XOR
        node_start = numa_node * self.memory_per_node
        local_start = start_address - node_start
        buddy_local = local_start ^ size
        buddy_start = node_start + buddy_local
        
        # Find buddy block in same node
        buddy = None
        for b in self.blocks:
            if (b.start == buddy_start and b.size == size and 
                not b.allocated and b.numa_node == numa_node):
                buddy = b
                break

        if buddy is None:
            return

        # Merge the blocks
        merged_start = min(start_address, buddy_start)
        merged_size = size * 2

        # Remove both buddy blocks
        block_to_remove = None
        for b in self.blocks:
            if b.start == start_address and b.size == size and not b.allocated:
                block_to_remove = b
                break
        
        if block_to_remove:
            self.blocks.remove(block_to_remove)
        
        if buddy in self.blocks:
            self.blocks.remove(buddy)

        # Add merged block
        merged_block = Block(start=merged_start, size=merged_size, 
                           allocated=False, numa_node=numa_node)
        self.blocks.append(merged_block)
        self.blocks.sort(key=lambda b: b.start)

        steps.append({
            "action": "merge",
            "address1": start_address,
            "address2": buddy_start,
            "merged_address": merged_start,
            "size": merged_size,
            "numa_node": numa_node,
            "message": f"Merged blocks at {start_address} and {buddy_start} within NUMA node {numa_node}"
        })

        # Try to merge the larger block
        self._merge_buddies(merged_start, merged_size, numa_node, steps)

    def get_visualization_data(self) -> List[Block]:
        """Get current state of blocks for visualization"""
        return sorted(self.blocks, key=lambda b: b.start)

    def get_numa_node_stats(self) -> dict:
        """Get statistics for each NUMA node"""
        stats = {}
        for node in range(self.num_numa_nodes):
            blocks_in_node = [b for b in self.blocks if b.numa_node == node]
            used = sum(b.size for b in blocks_in_node if b.allocated)
            free = self.memory_per_node - used
            huge_pages = len([b for b in blocks_in_node if b.allocated and b.is_huge_page])
            regular_pages = len([b for b in blocks_in_node if b.allocated and not b.is_huge_page])
            stats[node] = {
                "total": self.memory_per_node,
                "used": used,
                "free": free,
                "block_count": len(blocks_in_node),
                "huge_pages": huge_pages,
                "regular_pages": regular_pages
            }
        return stats

    def reset(self):
        """Reset allocator to initial state"""
        self._initialize_numa_blocks()
        self.allocation_steps = []
        self.process_counter = 0
        self.process_node_affinity = {}
