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
    struct alloc* new_node = malloc(sizeof(struct alloc));
    new_node->addr = addr;
    new_node->order = order;
    new_node->node = node;
    new_node->next = allocated_list;
    allocated_list = new_node;
}

int remove_allocated(long long addr, int* order, int* node) {
    struct alloc* curr = allocated_list;
    struct alloc* prev = NULL;

    while (curr) {
        if (curr->addr == addr) {
            *order = curr->order;
            *node  = curr->node;

            if (prev) prev->next = curr->next;
            else allocated_list = curr->next;

            free(curr);
            return 1;
        }
        prev = curr;
        curr = curr->next;
    }
    return 0;
}



void add_block(int node, int order, long long addr) {
    struct node* new_node = malloc(sizeof(struct node));
    new_node->addr = addr;
    new_node->next = NULL;

    struct node* curr = free_lst[node][order];
    struct node* prev = NULL;

    while (curr && curr->addr < addr) {
        prev = curr;
        curr = curr->next;
    }

    if (!prev) {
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
            else free_lst[node][order] = curr->next;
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

    /* -------- FREE MEMORY -------- */
    for (int n = 0; n < NUM_NODES; n++) {
        printf("\n[Node %d - FREE BLOCKS]\n", n);

        for (int i = 0; i <= NODE_ORDER; i++) {
            long long size = (1LL << i);
            printf("Order %d (size %lld): ", i, size);

            struct node* curr = free_lst[n][i];

            if (!curr) {
                printf("Empty");
            } else {
                while (curr) {
                    printf("[Addr:%lld Size:%lld] ",
                           curr->addr,
                           size);
                    curr = curr->next;
                }
            }
            printf("\n");
        }
    }

    printf("\n[ALLOCATED BLOCKS]\n");

    struct alloc* curr = allocated_list;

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

            curr = curr->next;
        }
    }

    printf("==================================\n");
}


void initialise() {
    long long total = (1LL << MAX_ORDER);
    long long per_node = total / NUM_NODES;

    NODE_ORDER = 0;
    while ((1LL << NODE_ORDER) < per_node)
        NODE_ORDER++;

    for (int n = 0; n < NUM_NODES; n++) {
        for (int i = 0; i <= NODE_ORDER; i++)
            free_lst[n][i] = NULL;

        add_block(n, NODE_ORDER, n * per_node);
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
        add_block(node, i, addr + (1LL << i));
    }

    return addr;
}



long long allocate(long long size, int preferred_node, int is_huge) {

    int order = 0;
    while ((1LL << order) < size)
        order++;

    printf("Allocation Request (size=%lld, huge=%d)\n", size, is_huge);

    for (int d = 0; d < NUM_NODES; d++) {
        for (int n = 0; n < NUM_NODES; n++) {

            if (abs(n - preferred_node) == d) {

                if (is_huge) {
                    for (int i = order; i <= NODE_ORDER; i++) {
                        if (free_lst[n][i]) {
                            long long addr = remove_block(n, i);

                            add_allocated(addr, i, n);

                            printf("HUGE Alloc Node %d [%lld-%lld]\n",
                                n, addr, addr + (1LL << i) - 1);
                            return addr;
                        }
                    }
                }


                long long addr = allocate_from_node(n, order);

                if (addr != -1) {
                    add_allocated(addr, order, n);

                    printf("Alloc Node %d [%lld-%lld]\n",
                        n, addr, addr + (1LL << order) - 1);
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
        printf("Invalid address\n");
        return;
    }

    while (order < NODE_ORDER) {
        long long buddy = addr ^ (1LL << order);

        if (!remove_specific_block(node, order, buddy))
            break;

        if (buddy < addr) addr = buddy;
        order++;
    }

    add_block(node, order, addr);

    printf("Freed Node %d [%lld-%lld]\n",
        node, addr, addr + (1LL << order) - 1);
}



int main() {

    printf("Enter MAX_ORDER: ");
    scanf("%d", &MAX_ORDER);

    printf("Enter NUMA nodes: ");
    scanf("%d", &NUM_NODES);

    free_lst = malloc(NUM_NODES * sizeof(struct node**));

    for (int i = 0; i < NUM_NODES; i++)
        free_lst[i] = malloc((MAX_ORDER + 1) * sizeof(struct node*));

    initialise();

    int choice, node, huge;
    long long size, addr;

    while (1) {
        printf("\n1. Allocate\n2. Free\n3. Display\n4. Exit\n");
        scanf("%d", &choice);

        if (choice == 1) {
            printf("Enter size: ");
            scanf("%lld", &size);

            printf("Preferred node: ");
            scanf("%d", &node);

            printf("Huge? (1/0): ");
            scanf("%d", &huge);

            display();
            allocate(size, node, huge);
            display();
        }

        else if (choice == 2) {
            printf("Enter address: ");
            scanf("%lld", &addr);

            deallocate(addr);
            display();
        }

        else if (choice == 3) {
            display();
        }

        else break;
    }

    return 0;
}