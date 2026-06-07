#include <stdio.h>
#include <stdlib.h>

int MAX_ORDER;
int NUM_NODES;
int NODE_ORDER;



struct node {
    long long addr;
    struct node *next;
};

struct node*** free_lst;



struct alloc {
    long long addr;
    int order;
    int node;
    struct alloc* next;
};

struct alloc* allocated_list = NULL;



void add_allocated(long long addr, int order, int node) {
    struct alloc* new_node = (struct alloc*)malloc(sizeof(struct alloc));
    if (!new_node) { printf("Memory allocation failed\n"); exit(1); }
    new_node->addr  = addr;
    new_node->order = order;
    new_node->node  = node;
    new_node->next  = allocated_list;
    allocated_list  = new_node;
}

int remove_allocated(long long addr, int* order, int* node) {
    struct alloc* curr = allocated_list;
    struct alloc* prev = NULL;

    while (curr) {
        if (curr->addr == addr) {
            *order = curr->order;
            *node  = curr->node;

            if (prev) prev->next = curr->next;
            else      allocated_list = curr->next;

            free(curr);
            return 1;
        }
        prev = curr;
        curr = curr->next;
    }
    return 0;
}



void add_block(int node, int order, long long addr) {
    struct node* new_node = (struct node*)malloc(sizeof(struct node));
    if (!new_node) { printf("Memory allocation failed\n"); exit(1); }
    new_node->addr = addr;
    new_node->next = NULL;

    struct node* curr = free_lst[node][order];
    struct node* prev = NULL;

    while (curr && curr->addr < addr) {
        prev = curr;
        curr = curr->next;
    }

    if (prev == NULL) {
        new_node->next = free_lst[node][order];
        free_lst[node][order] = new_node;
    } else {
        new_node->next = curr;
        prev->next = new_node;
    }
}



int remove_specific_block(int node, int order, long long addr) {
    struct node* curr = free_lst[node][order];
    struct node* prev = NULL;

    while (curr) {
        if (curr->addr == addr) {
            if (prev) prev->next = curr->next;
            else      free_lst[node][order] = curr->next;

            free(curr);
            return 1;
        }
        prev = curr;
        curr = curr->next;
    }
    return 0;
}



long long remove_block(int node, int order) {
    if (!free_lst[node][order]) return -1;

    struct node* temp = free_lst[node][order];
    long long addr = temp->addr;

    free_lst[node][order] = temp->next;
    free(temp);

    return addr;
}



void display() {
    printf("\n========== MEMORY STATE ==========\n");

    long long total_free = 0;

    
    for (int n = 0; n < NUM_NODES; n++) {
        printf("\n[Node %d - FREE MEMORY]\n", n);

        for (int i = 0; i <= NODE_ORDER; i++) {
            long long size = (1LL << i);
            printf("Order %d (Block Size %lld): ", i, size);

            struct node* curr = free_lst[n][i];

            if (!curr) {
                printf("Empty");
            } else {
                while (curr) {
                    printf("[Addr:%lld Size:%lld] ",
                           curr->addr, size);

                    total_free += size;
                    curr = curr->next;
                }
            }
            printf("\n");
        }
    }

    printf("\n[ALLOCATED MEMORY]\n");

    struct alloc* curr = allocated_list;

    long long total_alloc = 0;

    if (!curr) {
        printf("None\n");
    } else {
        while (curr) {
            long long size = (1LL << curr->order);

            printf("Node:%d | Addr:%lld | Size:%lld | Range:[%lld-%lld]\n",
                   curr->node,
                   curr->addr,
                   size,
                   curr->addr,
                   curr->addr + size - 1);

            total_alloc += size;
            curr = curr->next;
        }
    }

    long long total_memory = (1LL << MAX_ORDER);

    printf("\n----------- SUMMARY -----------\n");
    printf("Total Memory     : %lld\n", total_memory);
    printf("Allocated Memory : %lld\n", total_alloc);
    printf("Free Memory      : %lld\n", total_free);

    

    printf("================================\n");
}

void display_allocated() {
    printf("\n--- Allocated Blocks ---\n");

    struct alloc* curr = allocated_list;

    if (!curr) {
        printf("None\n");
        return;
    }

    while (curr) {
        long long size = (1LL << curr->order);
        printf("Node: %d | Start: %lld | Range: [%lld-%lld] | Size: %lld\n",
               curr->node,
               curr->addr,
               curr->addr,
               curr->addr + size - 1,
               size);
        curr = curr->next;
    }
    printf("-------------------------\n");
}


void initialise() {
    long long total_memory    = (1LL << MAX_ORDER);
    long long per_node_memory = total_memory / NUM_NODES;

    if (per_node_memory < 2) {
        printf("Too many nodes: memory per node too small\n");
        exit(1);
    }

    NODE_ORDER = 0;
    while ((1LL << NODE_ORDER) < per_node_memory)
        NODE_ORDER++;

    for (int n = 0; n < NUM_NODES; n++) {
        for (int i = 0; i <= NODE_ORDER; i++)
            free_lst[n][i] = NULL;

        long long base = (long long)n * per_node_memory;
        add_block(n, NODE_ORDER, base);
    }
}


long long allocate_from_node(int node, int order) {
    int i = order;

    while (i <= NODE_ORDER && free_lst[node][i] == NULL)
        i++;

    if (i > NODE_ORDER) return -1;

    long long addr = remove_block(node, i);

    while (i > order) {
        i--;
        long long buddy = addr + (1LL << i);
        add_block(node, i, buddy);
    }

    return addr;
}
 
long long allocate(long long size, int preferred_node) {
    if (size <= 0) {
        printf("Invalid size\n");
        return -1;
    }

    if (preferred_node < 0 || preferred_node >= NUM_NODES) {
        printf("Invalid node\n");
        return -1;
    }

    int order = 0;
    while ((1LL << order) < size)
        order++;

    printf("NUMA Allocation\n");

    for (int d = 0; d < NUM_NODES; d++) {
        for (int n = 0; n < NUM_NODES; n++) {
            if (abs(n - preferred_node) == d) {
                long long addr = allocate_from_node(n, order);

                if (addr != -1) {
                    printf("Allocated in Node %d: [%lld-%lld]\n",
                           n, addr, addr + (1LL << order) - 1);

                    add_allocated(addr, order, n);
                    return addr;
                }
            }
        }
    }

    printf("No memory available\n");
    return -1;
}


void deallocate(long long addr) {
    int order, node;

    if (!remove_allocated(addr, &order, &node)) {
        printf("Error: Address not allocated!\n");
        return;
    }

    if (addr % (1LL << order) != 0) {
        printf("Error: Alignment issue!\n");
        return;
    }

    while (order < NODE_ORDER) {
        long long buddy = addr ^ (1LL << order);

        if (!remove_specific_block(node, order, buddy))
            break;

        if (buddy < addr)
            addr = buddy;

        order++;
    }

    add_block(node, order, addr);

    printf("Freed in Node %d: [%lld-%lld]\n",
           node, addr, addr + (1LL << order) - 1);
}



void cleanup() {
    for (int n = 0; n < NUM_NODES; n++) {
        for (int i = 0; i <= NODE_ORDER; i++) {
            struct node* curr = free_lst[n][i];
            while (curr) {
                struct node* temp = curr;
                curr = curr->next;
                free(temp);
            }
        }
        free(free_lst[n]);
    }
    free(free_lst);

    struct alloc* curr = allocated_list;
    while (curr) {
        struct alloc* temp = curr;
        curr = curr->next;
        free(temp);
    }
}


int main() {
    printf("Enter MAX_ORDER (1-62): ");
    if (scanf("%d", &MAX_ORDER) != 1 || MAX_ORDER <= 0 || MAX_ORDER > 62) {
        printf("Invalid MAX_ORDER (1-62 allowed)\n");
        return 0;
    }

    printf("Enter NUMA nodes: ");
    if (scanf("%d", &NUM_NODES) != 1 || NUM_NODES <= 0) {
        printf("Invalid NUMA nodes\n");
        return 0;
    }

    if ((long long)NUM_NODES > (1LL << MAX_ORDER)) {
        printf("Too many NUMA nodes\n");
        return 0;
    }

    free_lst = (struct node***)malloc(NUM_NODES * sizeof(struct node**));
    if (!free_lst) { printf("Memory allocation failed\n"); return 0; }

    for (int i = 0; i < NUM_NODES; i++) {
        free_lst[i] = (struct node**)malloc((MAX_ORDER + 1) * sizeof(struct node*));
        if (!free_lst[i]) { printf("Memory allocation failed\n"); return 0; }
    }

    initialise();

    int choice, node;
    long long size, addr;

    while (1) {
        printf("\n1. Allocate\n2. Free\n3. Display\n4. Exit\n");
        printf("Enter choice: ");

        if (scanf("%d", &choice) != 1) {
            printf("Invalid input\n");
            break;
        }

        if (choice == 1) {
            printf("Enter size: ");
            if (scanf("%lld", &size) != 1 || size <= 0) {
                printf("Invalid size\n");
                continue;
            }

            printf("Preferred node: ");
            if (scanf("%d", &node) != 1 || node < 0 || node >= NUM_NODES) {
                printf("Invalid node\n");
                continue;
            }

            display();
            allocate(size, node);
            display();
        }
        else if (choice == 2) {
            display();
            display_allocated();

            printf("Enter start address to free: ");
            if (scanf("%lld", &addr) != 1 || addr < 0) {
                printf("Invalid address\n");
                continue;
            }

            deallocate(addr);
            display();
        }
        else if (choice == 3) {
            display();
        }
        else if (choice == 4) {
            cleanup();
            break;
        }
        else {
            printf("Invalid choice\n");
        }
    }

    return 0;
}