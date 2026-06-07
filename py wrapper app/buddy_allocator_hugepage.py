"""
Buddy Allocator with Huge Page Support - Memory allocation with huge page threshold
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
    is_huge_page: bool = False  # true if block meets huge page threshold

    def end(self) -> int:
        return self.start + self.size


class BuddyAllocatorHugePage:
    """Buddy Allocator with Huge Page support"""

    def __init__(self, total_memory: int, huge_page_threshold: int = 512):
        """
        Initialize buddy allocator with huge page support
        
        Args:
            total_memory: Total memory size (must be power of 2)
            huge_page_threshold: Minimum size to qualify as huge page
        """
        # Find nearest power of 2
        self.total_memory = 2 ** math.ceil(math.log2(total_memory))
        self.min_block_size = 1
        self.huge_page_threshold = huge_page_threshold
        
        # Free lists for each power of 2 size
        self.free_lists = {}
        self._setup_free_lists()
        
        # Track all blocks for visualization
        self.blocks: List[Block] = [
            Block(start=0, size=self.total_memory, allocated=False)
        ]
        self.allocation_steps: List[dict] = []
        self.process_counter = 0

    def _setup_free_lists(self):
        """Initialize free lists for all power-of-2 sizes"""
        size = self.min_block_size
        while size <= self.total_memory:
            self.free_lists[size] = []
            size *= 2

    def _get_power_of_2(self, size: int) -> int:
        """Get next power of 2 greater than or equal to size"""
        return 2 ** math.ceil(math.log2(size))

    def allocate(self, size: int, process_name: str = None) -> Tuple[Optional[int], List[dict]]:
        """
        Allocate memory using buddy allocator with huge page support
        
        Args:
            size: Size to allocate
            process_name: Name of process requesting memory
            
        Returns:
            (allocated_address, steps_taken)
        """
        if process_name is None:
            self.process_counter += 1
            process_name = f"Process_{self.process_counter}"

        # Check if this will be a huge page
        is_huge_page = size >= self.huge_page_threshold
        
        # Convert to power of 2 (round up)
        size = self._get_power_of_2(size)

        steps = []
        page_type = "HUGE PAGE" if is_huge_page else "REGULAR PAGE"
        steps.append({
            "action": "request",
            "size": size,
            "process": process_name,
            "page_type": page_type,
            "message": f"{process_name} requested {size} bytes [{page_type}]"
        })

        # Find suitable block by recursively splitting
        address = self._find_and_allocate(size, process_name, is_huge_page, steps)
        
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
                "message": f"Failed to allocate {size} bytes - insufficient memory"
            })

        self.allocation_steps = steps
        return address, steps

    def _find_and_allocate(self, size: int, process_name: str, is_huge_page: bool, steps: list) -> Optional[int]:
        """Recursively find and allocate memory"""
        # Check if we have a free block of this size
        free_blocks = [b for b in self.blocks if not b.allocated and b.size == size]
        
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
                "is_huge_page": is_huge_page,
                "message": f"Allocated block at {address} of size {size} {'(HUGE PAGE)' if is_huge_page else ''}"
            })
            return address

        # Need to find a larger block to split
        larger_size = size * 2
        if larger_size > self.total_memory:
            return None

        # Recursively find a larger block
        larger_block = self._find_block_to_split(larger_size)
        
        if larger_block is None:
            return None

        # Split the block until we get to the size we need
        self._split_block(larger_block, size, steps)
        
        # Try allocation again
        return self._find_and_allocate(size, process_name, is_huge_page, steps)
    
    def _find_block_to_split(self, size: int) -> Optional[Block]:
        """Find a free block of given size or larger"""
        # Look for exact size first
        for block in self.blocks:
            if not block.allocated and block.size == size:
                return block
        
        # Look for larger sizes
        larger_size = size * 2
        while larger_size <= self.total_memory:
            for block in self.blocks:
                if not block.allocated and block.size == larger_size:
                    # Need to split this down
                    temp_size = larger_size
                    current_block = block
                    
                    while temp_size > size:
                        self._split_block(current_block, size, [])
                        temp_size = temp_size // 2
                        # Find the newly created block at current_block.start
                        current_block = next((b for b in self.blocks 
                                            if b.start == current_block.start and 
                                            b.size == temp_size and 
                                            not b.allocated), None)
                        if current_block is None:
                            return None
                    
                    return current_block
            
            larger_size *= 2
        
        return None

    def _split_block(self, block: Block, buddy_size: int, steps: list):
        """Split a block into two buddies"""
        if block.size <= buddy_size:
            return

        # Remove the original block
        self.blocks.remove(block)

        # Create two buddy blocks
        buddy1 = Block(start=block.start, size=block.size // 2, allocated=False)
        buddy2 = Block(start=block.start + block.size // 2, 
                      size=block.size // 2, allocated=False)

        self.blocks.append(buddy1)
        self.blocks.append(buddy2)
        self.blocks.sort(key=lambda b: b.start)

        if steps is not None and len(steps) >= 0:
            steps.append({
                "action": "split",
                "original_size": block.size,
                "new_size": buddy1.size,
                "address": block.start,
                "message": f"Split block at {block.start} (size {block.size}) into 2 blocks of {buddy1.size}"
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
        is_huge_page = block.is_huge_page

        steps.append({
            "action": "deallocate",
            "address": address,
            "size": size,
            "process": process_name,
            "is_huge_page": is_huge_page,
            "message": f"Deallocating {size} bytes from {process_name} {'(HUGE PAGE)' if is_huge_page else ''}"
        })

        block.allocated = False
        block.process_id = None

        # Try to merge buddies
        self._merge_buddies(address, size, steps)

        self.allocation_steps = steps
        return steps

    def _merge_buddies(self, start_address: int, size: int, steps: list):
        """Recursively merge buddy blocks"""
        if size >= self.total_memory:
            return

        # Calculate buddy address using XOR
        buddy_start = start_address ^ size
        
        # Find buddy block
        buddy = None
        for b in self.blocks:
            if b.start == buddy_start and b.size == size and not b.allocated:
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
        merged_block = Block(start=merged_start, size=merged_size, allocated=False)
        self.blocks.append(merged_block)
        self.blocks.sort(key=lambda b: b.start)

        steps.append({
            "action": "merge",
            "address1": start_address,
            "address2": buddy_start,
            "merged_address": merged_start,
            "size": merged_size,
            "message": f"Merged blocks at {start_address} and {buddy_start} into block of size {merged_size}"
        })

        # Try to merge the larger block
        self._merge_buddies(merged_start, merged_size, steps)

    def get_visualization_data(self) -> List[Block]:
        """Get current state of blocks for visualization"""
        return sorted(self.blocks, key=lambda b: b.start)

    def reset(self):
        """Reset allocator to initial state"""
        self.blocks = [Block(start=0, size=self.total_memory, allocated=False)]
        self.allocation_steps = []
        self.process_counter = 0
