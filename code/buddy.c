#include <stdio.h>
#include <stdlib.h>

int MAX_ORDER;


struct node {
    int addr;
    struct node *next;
};

struct node** free_lst;


struct alloc {
    int addr;
    int order;
    struct alloc* next;
};

struct alloc* allocated_list = NULL;


void add_allocated(int addr, int order) {
    struct alloc* new_node = (struct alloc*)malloc(sizeof(struct alloc));
    new_node->addr = addr;
    new_node->order = order;
    new_node->next = allocated_list;
    allocated_list = new_node;
}

int find_and_remove_allocated(int addr, int *order) {
    struct alloc *curr = allocated_list, *prev = NULL;

    while (curr) {
        if (curr->addr == addr) {
            *order = curr->order;

            if (prev)
                prev->next = curr->next;
            else
                allocated_list = curr->next;

            free(curr);
            return 1;
        }
        prev = curr;
        curr = curr->next;
    }
    return 0;
}


void add_block(int order, int addr) {
    struct node* new_node = (struct node*)malloc(sizeof(struct node));
    new_node->addr = addr;
    new_node->next = NULL;

    struct node* curr = free_lst[order];
    struct node* prev = NULL;

    while (curr && curr->addr < addr) {
        prev = curr;
        curr = curr->next;
    }

    if (prev == NULL) {
        new_node->next = free_lst[order];
        free_lst[order] = new_node;
    } else {
        new_node->next = curr;
        prev->next = new_node;
    }
}


int remove_specific_block(int order, int addr) {
    struct node *curr = free_lst[order], *prev = NULL;

    while (curr) {
        if (curr->addr == addr) {
            if (prev)
                prev->next = curr->next;
            else
                free_lst[order] = curr->next;

            free(curr);
            return 1;
        }
        prev = curr;
        curr = curr->next;
    }
    return 0;
}


int remove_block(int order) {
    if (!free_lst[order]) return -1;

    struct node* temp = free_lst[order];
    int addr = temp->addr;

    free_lst[order] = temp->next;
    free(temp);

    return addr;
}


void display() {
    printf("\n----- Memory State -----\n");

    for (int i = 0; i <= MAX_ORDER; i++) {
        int size = (1 << i);
        printf("Order %d (size %d): ", i, size);

        struct node* curr = free_lst[i];

        if (!curr) printf("Empty");
        else {
            while (curr) {
                printf("[%d-%d] ", curr->addr, curr->addr + size - 1);
                curr = curr->next;
            }
        }
        printf("\n");
    }
    printf("------------------------\n");
}


void initialise() {
    for (int i = 0; i <= MAX_ORDER; i++)
        free_lst[i] = NULL;

    add_block(MAX_ORDER, 0);
}


int allocate(int size) {
    if (size <= 0) {
        printf("Invalid size\n");
        return -1;
    }

    int order = 0;
    while ((1 << order) < size)
        order++;

    int i = order;
    while (i <= MAX_ORDER && free_lst[i] == NULL)
        i++;

    if (i > MAX_ORDER) {
        printf("No memory available\n");
        return -1;
    }

    int addr = remove_block(i);

    while (i > order) {
        i--;
        int buddy = addr + (1 << i);
        add_block(i, buddy);
    }

    add_allocated(addr, order);

    printf("Allocated [%d-%d]\n", addr, addr + (1 << order) - 1);
    return addr;
}

void display_allocated() {
    printf("\n--- Allocated Blocks ---\n");

    struct alloc* curr = allocated_list;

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


void deallocate(int addr) {
    int order;

    if (!find_and_remove_allocated(addr, &order)) {
        printf("Error: Address not allocated!\n");
        return;
    }

    if (addr % (1 << order) != 0) {
        printf("Error: Alignment issue!\n");
        return;
    }

    while (order < MAX_ORDER) {
        int buddy = addr ^ (1 << order);

        if (!remove_specific_block(order, buddy))
            break;

        if (buddy < addr)
            addr = buddy;

        order++;
    }

    add_block(order, addr);

    printf("Freed [%d-%d]\n", addr, addr + (1 << order) - 1);
}


void cleanup() {
    for (int i = 0; i <= MAX_ORDER; i++) {
        struct node* curr = free_lst[i];
        while (curr) {
            struct node* temp = curr;
            curr = curr->next;
            free(temp);
        }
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
    printf("Enter max order: ");
    scanf("%d", &MAX_ORDER);

    if (MAX_ORDER <= 0 || MAX_ORDER > 20) {
        printf("Invalid MAX_ORDER\n");
        return 0;
    }

    free_lst = (struct node**)malloc((MAX_ORDER + 1) * sizeof(struct node*));

    initialise();

    int choice, size, addr;

    while (1) {
        printf("\n1. Allocate\n2. Free\n3. Display\n4. Exit\n");
        printf("Enter choice: ");
        scanf("%d", &choice);

        if (choice == 1) {
            printf("Enter size: ");
            scanf("%d", &size);

            display();
            allocate(size);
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
            cleanup();
            break;
        }
        else {
            printf("Invalid choice\n");
        }
    }

    return 0;
}
