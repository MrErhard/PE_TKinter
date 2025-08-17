import tkinter as tk
from tkinter import messagebox, ttk
import os
import sqlite3
import json
from datetime import datetime


cart = {}
cart_list = {}
selected_addons = {}
discount_applied = False #Set to False at the start ...

def initialize_database():
    with sqlite3.connect('flower_shop.db') as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT,
                customer_name TEXT, 
                items TEXT,
                addons TEXT,
                total REAL,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

def load_data():
    try:
        base_dir = os.path.dirname(__file__)
        flowers_file = os.path.join(base_dir, 'data', 'flowers.json')
        addons_file = os.path.join(base_dir, 'data', 'addons.json')

        with open(flowers_file) as f:
            flowers = json.load(f)
        with open(addons_file) as f:
            add_ons = json.load(f)
        return flowers, add_ons
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error loading data: {e}")
        return {}, {}

def exit_app():
    root.quit()

def add_to_cart():
    #flower_var is the variable from the combobox selection. 
    flower_item = flower_var.get()
    if not flower_item:
        messagebox.showerror("Selection Error", "Please select a flower before adding to cart.")
        return
    # returns the stock number for this item. 
    available_stock = flowers[flower_item]['stock']
    try: 
        quantity = int(quantity_entry.get())
        if quantity <= 0:
            raise ValueError("Quantity must be a positive integer.")
    except ValueError as e:
        messagebox.showerror("Invalid Quantity", str(e))
        return

    if flower_item in cart:
        already_in_cart = cart[flower_item]['quantity']
    else:
        already_in_cart = 0
    #Adds up the quantity just selected + already in the cart. If not enought remaining, it displays message.
    if quantity + already_in_cart > available_stock :
        remaining = available_stock - already_in_cart
        messagebox.showerror("Stock Error",f"Only {remaining} {flower_item}(s) left in stock.")
        return
    
    if flower_item in cart:
        # If the item is already in the cart, it increases the selected quantity. 
        cart[flower_item]['quantity'] += quantity
    else:
        # Adds the item to the cart (if not already there)
        cart[flower_item] = { 'price' : flowers[flower_item]['price'], 'quantity': quantity}
    
    update_cart()
    compute_total()

def compute_total():
    #total is the real payable amount.
    total = sum(d['price'] * d['quantity'] for d in cart.values())
    total += sum(selected_addons.values())
    #Sum up the addons and add them to the total.
    addon_total = 0
    for addon_price in selected_addons.values():
        addon_total += addon_price
    total += addon_total
    #If total is larger than $180, apply a 10% discount.
    if total > 180:
        discount_applied = True
        total = total * 0.9 #calculate and reduce the total by a 10% discount. 
        total_label.config(text=f"Total: ${total:.2f} (10% discount applied)")
    else:
        total_label.config(text=f"Total: ${total:.2f}")

def proceed_order():
    if not cart:
        messagebox.showerror("Error", "Cart is empty!")
        return
    # .strip removes any leading and trailing spaces from the name.
    customer_name = name_entry.get().strip().title()
    if not customer_name:
        messagebox.showerror("Error", "Customer name is required!")
        return 
    
    total = float(total_label.cget("text")[8:14])
    #Save order to SQLite database
    try:
        with sqlite3.connect('flower_shop.db') as conn:
            cursor = conn.cursor()
            # cursor.execute('''
            #     INSERT INTO orders (invoice_number, customer_name, items, addons, total)
            #             VALUES (?,?,?,?,?)
            #     ''', (invoice_number, customer_name, json.dumps(cart), json.dumps(selected_add_ons), total))
            cursor.execute('''
                INSERT INTO orders (customer_name, items, addons, total)
                        VALUES (?,?,?,?)
                ''', (customer_name, json.dumps(cart), json.dumps(selected_addons), total))
            conn.commit()  
    except():
        messagebox("Error","Can't ")  

    #Reduce stock after order is placed.
    for item, details in cart.items():
        flowers[item]['stock'] -= details['quantity']

    save_flower_data()
    messagebox("Success","Order successfully placed!")
    
def save_flower_data():
    #update the stock in the flowers.json
    with open('data/flowers.json','r') as file:
        flower_data = json.load(file)    

    for flower_name, details in cart.items():
        if flower_name in flower_data:
            flower_data[flower_name]['stock'] -= details['quantity']
            if flower_data[flower_name]['stock'] < 0:
                flower_data[flower_name]['stock'] = 0 #prevent negative stock
    with open('data/flowers.json','w') as file:
        json.dump(flower_data,file, indent=4)
 
    total = float(total_label.cget("text")[8:14])
    #Create invoice number and date.
    invoice_date = datetime.now().strftime('%Y-%m-%d %H%M%S')
    customer_name = name_entry.get().strip().title()
    invoice_number = f"INV_{customer_name.replace(' ', '_')}_{invoice_date}"

    invoice_filename = f"{invoice_number}.txt"
    with open(invoice_filename, 'w') as f:
            f.write("========================================\n")
            f.write("           Flower Shop INVOICE\n")
            f.write("========================================\n\n")
            f.write(f"Invoice Number : {invoice_number}\n")
            f.write(f"Customer Name  : {customer_name}\n")
            f.write(f"Date           : {datetime.now().strftime('%Y-%m-%d %H%M%S')}\n\n")
            f.write("----------------------------------------\n")
            f.write("------------------Items-----------------\n")
            for item, details in cart.items():
                f.write(f"- {item}: {details['quantity']} x ${details['price']} = ${details['quantity'] * details['price']:.2f} \n")
            f.write("------------------Add-Ons-----------------\n")
            for addon, price in selected_addons.items():
                f.write(f"- {addon}: @ ${price:.2f} \n")
            f.write("\n")
            if discount_applied:
                f.write(f"Subtotal      :  ${(total):.2f} \n")
                f.write(f"Discount(10%) : -${(total*0.1):.2f} \n")
                total = total-total*0.1
            f.write(f"Total         :  ${total:.2f} \n")

            f.write("========================================\n")
            f.write("     Thank you for shopping with us!\n")
            f.write("========================================\n")


    return

def cancel_order():
    return

def reset_order():
    global cart, selected_addons
    cart.clear()
    selected_addons.clear()
    name_entry.delete(0,tk.END)
    #set each add on option to not being ticked. 
    for var in add_ons.values():
        var.set(0)

    update_cart() #Call to update_cart
    compute_total()    

def remove_from_cart():
    item = flower_var.get() #Remove the item selected in the dropbox
    if item in cart:
        del cart[item]
    
    update_cart()
    compute_total()
    return

def view_orders():
    try:
        with sqlite3.connect('flower_shop.db') as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM orders')
            orders = cursor.fetchall()
            for order in orders:
                print (order)
    except():
        messagebox("Database Error",str(e))  
        return

# def view_ordersx():
#     try:
#         with sqlite3.connect('flower_shop.db') as conn:
#             conn.row_factory = sqlite3.Row  # Allows dict-like column access
#             cursor = conn.cursor()
#             cursor.execute('SELECT * FROM orders')
#             orders = cursor.fetchall()
            
#             for order in orders:
#                 print(f"{order['item']}: {order['quantity']}")
    
#     except Exception as e:
#         messagebox.showerror("Database Error", str(e))
#         return

def delete_orders():
    return

def check_stock_limit():

    return

def update_cart():
    """
         update_cart is responsible for refreshing the contents of a Tkinter Listbox named cart_list 
         based on the current state of a cart dictionary.
    """
    #Clears the listbox from top to bottom.
    cart_listbox.delete(0, tk.END) 
    #Inserts items from the cart into the list box cart_listbox.
    for item, details in cart.items():
        cart_listbox.insert(tk.END, f"{item}:{details['quantity']} @ ${details['price']}")
    
    #Inserts items from the cart into the list box cart_listbox.
    for addon, price in selected_addons.items():
        #cart_listbox.insert(tk.END, f"{item}:@ ${details['']}")
        cart_listbox.insert(tk.END, f"{addon} @ ${price:.2f}")
        
    # line_total = details['price'] * details['quantity']
    # cart_list.insert(tk.END, f"{item}: {details['quantity']} x ${details['price']:.2f} = ${line_total:.2f}")
    return

def select_addon(addon, price, var):
    """
    Updates the global selected_addons dictionary when a checkbox is toggled.

    addon: str  - name of the add-on
    price: float/int - price of the add-on
    var: tk.IntVar - linked checkbox variable
    """
    if var.get():  # If checkbox is checked
        selected_addons[addon] = price
    else:  # If unchecked
        selected_addons.pop(addon, None)
    
    print("Selected add-ons:", selected_addons)  # For debugging
    update_cart()
    compute_total()

    
def create_widgets (root, flowers, add_ons):
    global flower_var, quantity_entry, cart_listbox, total_label, name_entry
    flower_var = tk.StringVar() #Variable for combobox selection of the flower.

    main_frame = tk.Frame(root, bg="blue")
    main_frame.grid(row=0, column=0, padx=20, pady=20)

    # Header
    header_frame = tk.Frame(main_frame)
    header_frame.grid(row=0, column=0, columnspan=3, sticky="nsew", pady=10, padx=10)

    tk.Label(header_frame, text="Flower Order Form",
             font=("Arial", 30, "bold"), fg="purple").grid(row=0, column=0, sticky="ew")

    tk.Label(header_frame, text="Customer Name:").grid(row=0, column=1)
    name_entry = tk.Entry(header_frame, width=40)
    name_entry.grid(row=0, column=2, sticky="ew")

    exit_btn = tk.Button(header_frame, text="Exit", width=10,command=exit_app, fg="black")
    exit_btn.grid(row=0, column=3, sticky="e", padx=10)
    #Order section
    order_frame = tk.Frame(main_frame)
    order_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=10, padx=10)
    tk.Label(order_frame, text="Select Flowers or Package").grid(row=0, column=0)
    flower_menu = ttk.Combobox(order_frame, textvariable=flower_var,
                               values=list(flowers.keys()))
    flower_menu.grid(row=1, column=0, sticky="ew") 
    tk.Label(order_frame, text="Add-ons:").grid(row=2, column=0, sticky="ew")
    add_vars = {}
    for i, (addon, price) in enumerate(add_ons.items()):
        add_vars[addon] = tk.IntVar()
        cb = tk.Checkbutton(order_frame, text=f"{addon} @ ${price}", variable=add_vars[addon],
            command=lambda a=addon, p=price, v=add_vars[addon]: select_addon(a,p,v))
        cb.grid(row=5 + i, column=0,sticky="w")
    # Quantity
    tk.Label(order_frame, text="Quantity").grid(row=0, column=1)
    quantity_entry = tk.Entry(order_frame, width=5)
    quantity_entry.grid(row=1, column=1)
    proceed_order_btn = tk.Button(order_frame, text="Proceed Order", width=10,command=proceed_order, fg="black")
    proceed_order_btn.grid(row=9, column=1, sticky="e", padx=10)
    cancel_order_btn = tk.Button(order_frame, text="Cancel Order", width=10,command=cancel_order, fg="black")
    cancel_order_btn.grid(row=9, column=2, sticky="e", padx=10)
    tk.Button(order_frame, text="Add to Cart", command=add_to_cart).grid(row=1, column=2, sticky="w")
    # Cart Section
    cart_frame = tk.Frame(main_frame)
    # displayed on the second colum (column numbering starts from 0!) of the main_frame
    cart_frame.grid(row=1, column=2, columnspan=3, sticky="nsew", pady=10, padx=10)
    tk.Label(cart_frame, text="Cart").grid(row=1, column=0) 
    cart_listbox = tk.Listbox(cart_frame)
    cart_listbox.grid(row=2,column=0, columnspan=3, rowspan=7)
    # Remove button, the command connects to the function remove_from_cart.
    remove_cart_btn = tk.Button(cart_frame, text="Remove", width=10,command=remove_from_cart, fg="black")
    remove_cart_btn.grid(row=9, column=0, sticky="e", padx=10)
    # Total cost 
    total_label = tk.Label(cart_frame, text="Total: $0.00")
    total_label.grid(row=9, column=1,sticky="e")  
    create_treeview(main_frame)  
    # View Orders button
    view_orders_btn = tk.Button(main_frame, text="View Orders", width=10,command=view_orders, fg="black")
    view_orders_btn.grid(row=21, column=0, columnspan=10, sticky="w", pady=10, padx=10)
    # Delete Orders button
    # delete_orders_btn = tk.Button(main_frame, text="Delete Orders", width=10,command=delete_orders, fg="black")
    # delete_orders_btn.grid(row=21, column=1, columnspan=10, sticky="e", pady=10, padx=10)    
    style = ttk.Style()
    style.configure("Blue.TButton",
        foreground="white",
        background="blue"
    )

    delete_orders_btn = ttk.Button(
        main_frame,
        text="Delete Orders",
        width=10,
        command=delete_orders,
        style="Blue.TButton"
    )
    delete_orders_btn.grid(row=21, column=1, columnspan=10, sticky="e", pady=10, padx=10)

    reset_order_btn = tk.Button(order_frame, text="Reset Order", width=10,command=reset_order, fg="black")
    reset_order_btn.grid(row=10, column=2, sticky="e", padx=10)
    update_cart()

def create_treeview(frame):
    global tree 
    columns = ("order_id", "customer_name", "items", "col1", "col2", "col3")
    tree = ttk.Treeview(frame, columns=columns, show="headings")
    for col in columns:
        tree.heading(col, text=col.replace('_',' ').capitalize())
        tree.column(col, width=140, anchor='w')
    tree.grid(row=12,column=0, columnspan=10,rowspan=5)

if __name__ == "__main__":
    root = tk.Tk()
    root.title("Flower Shop Order System")

    # Create a style for ttk widgets
    style = ttk.Style()
    style.theme_use("clam")  # <- enable theme that allows background color changes

    initialize_database()
    flowers, add_ons = load_data()
    create_widgets(root, flowers, add_ons)

    root.mainloop()
