#include <stdio.h>
#include <stdlib.h>



struct node {
    int addr;
    struct node *next;
};

struct alloc {
    int addr;
    int order;
    struct alloc *next;
};

int MAX_ORDER;
struct node **free_lst;
struct alloc *allocated_list = NULL;



int get_order(int size) {
    int order = 0;
    while ((1 << order) < size)
        order++;
    return order;
}



void add_block(int order, int addr) {
    struct node *new_node = malloc(sizeof(struct node));
    new_node->addr = addr;
    new_node->next = NULL;

    struct node *curr = free_lst[order], *prev = NULL;

    while (curr && curr->addr < addr) {
        prev = curr;
        curr = curr->next;
    }

    if (!prev) {
        new_node->next = free_lst[order];
        free_lst[order] = new_node;
    } else {
        new_node->next = curr;
        prev->next = new_node;
    }
}

int remove_block(int order) {
    if (!free_lst[order])
        return -1;

    struct node *temp = free_lst[order];
    int addr = temp->addr;

    free_lst[order] = temp->next;
    free(temp);

    return addr;
}



void add_allocated(int addr, int order) {
    struct alloc *new_node = malloc(sizeof(struct alloc));
    new_node->addr = addr;
    new_node->order = order;
    new_node->next = allocated_list;
    allocated_list = new_node;
}

int remove_allocated(int addr, int order) {
    struct alloc *curr = allocated_list, *prev = NULL;

    while (curr) {
        if (curr->addr == addr && curr->order == order) {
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



void display() {
    printf("\n========== MEMORY STATE ==========\n");

    int total_free = 0;

    for (int i = 0; i <= MAX_ORDER; i++) {
        int size = (1 << i);

        printf("Order %d (Block Size %d): ", i, size);

        struct node *curr = free_lst[i];

        if (!curr) {
            printf("Empty");
        } else {
            while (curr) {
                printf("[Addr:%d Size:%d] ",
                       curr->addr,
                       size);

                total_free += size;
                curr = curr->next;
            }
        }
        printf("\n");
    }

 
    printf("\n[ALLOCATED MEMORY]\n");

    struct alloc *curr = allocated_list;
    int total_alloc = 0;

    if (!curr) {
        printf("None\n");
    } else {
        while (curr) {
            int size = (1 << curr->order);

            printf("Addr:%d | Size:%d | Range:[%d-%d]\n",
                   curr->addr,
                   size,
                   curr->addr,
                   curr->addr + size - 1);

            total_alloc += size;
            curr = curr->next;
        }
    }

    int total_memory = (1 << MAX_ORDER);

    printf("\n----------- SUMMARY -----------\n");
    printf("Total Memory     : %d\n", total_memory);
    printf("Allocated Memory : %d\n", total_alloc);
    printf("Free Memory      : %d\n", total_free);

    

    printf("================================\n");
}


void display_allocated() {
    printf("\n--- Allocated Blocks ---\n");

    struct alloc *curr = allocated_list;

    if (!curr) {
        printf("None\n");
        return;
    }

    while (curr) {
        int size = (1 << curr->order);

        printf("Start: %d | Range: [%d-%d] | Size: %d\n",
               curr->addr,
               curr->addr,
               curr->addr + size - 1,
               size);

        curr = curr->next;
    }

    printf("-------------------------\n");
}



void initialise() {
    for (int i = 0; i <= MAX_ORDER; i++)
        free_lst[i] = NULL;

    add_block(MAX_ORDER, 0);
}


int allocate(int size, int is_huge) {

    if (size <= 0 || size > (1 << MAX_ORDER)) {
        printf("Invalid size\n");
        return -1;
    }

    int req_order = get_order(size);
    int i = req_order;

    if (is_huge) {
        while (i <= MAX_ORDER) {
            struct node *curr = free_lst[i], *prev = NULL;

            if (curr) {
                int addr = curr->addr;

                if (prev) prev->next = curr->next;
                else free_lst[i] = curr->next;

                free(curr);

                add_allocated(addr, i);

                printf("HUGE Alloc [%d-%d]\n",
                       addr, addr + (1 << i) - 1);
                return addr;
            }
            i++;
        }

        printf("No memory available\n");
        return -1;
    }


    while (i <= MAX_ORDER && !free_lst[i])
        i++;

    if (i > MAX_ORDER) {
        printf("No memory available\n");
        return -1;
    }

    int addr = remove_block(i);

    while (i > req_order) {
        i--;
        add_block(i, addr + (1 << i));
    }

    add_allocated(addr, req_order);

    printf("Allocated [%d-%d]\n",
           addr, addr + (1 << req_order) - 1);

    return addr;
}



void deallocate(int addr) {

    struct alloc *curr = allocated_list;

    while (curr) {
        if (curr->addr == addr) {
            int order = curr->order;

            remove_allocated(addr, order);

            while (order < MAX_ORDER) {
                int buddy = addr ^ (1 << order);

                struct node *c = free_lst[order], *p = NULL;

                while (c && c->addr < buddy) {
                    p = c;
                    c = c->next;
                }

                if (!c || c->addr != buddy)
                    break;

                if (p) p->next = c->next;
                else free_lst[order] = c->next;

                free(c);

                if (buddy < addr)
                    addr = buddy;

                order++;
            }

            add_block(order, addr);

            printf("Freed [%d-%d]\n",
                   addr, addr + (1 << order) - 1);
            return;
        }
        curr = curr->next;
    }

    printf("Invalid address!\n");
}


int main() {

    printf("Enter max order: ");
    scanf("%d", &MAX_ORDER);

    free_lst = malloc((MAX_ORDER + 1) * sizeof(struct node*));

    initialise();

    int choice, size, addr, huge;

    while (1) {

        printf("\n1. Allocate\n2. Free\n3. Display\n4. Exit\n");
        printf("Enter choice: ");
        scanf("%d", &choice);

        if (choice == 1) {
            printf("Enter size: ");
            scanf("%d", &size);

            printf("Huge page? (1 = Yes, 0 = No): ");
            scanf("%d", &huge);

            display();             
            allocate(size, huge);
            display();             
        }

        else if (choice == 2) {

            display();            
            display_allocated();

            printf("Enter start address to free: ");
            scanf("%d", &addr);

            deallocate(addr);

            display();             
        }

        else if (choice == 3) {
            display();
        }

        else if (choice == 4) {
            break;
        }

        else {
            printf("Invalid choice\n");
        }
    }

    return 0;
}