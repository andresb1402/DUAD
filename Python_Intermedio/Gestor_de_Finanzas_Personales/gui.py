import csv
import FreeSimpleGUI as sg

from data import json_file_reader, save_to_file, backup_corrupted_file, save_rejected_transactions, CorruptedFileError
from models import FinanceManager, Transaction

DB_FILE = "transactions.json"
CAT_FILE = "categories.json"
manager = FinanceManager()

default_categories_list = [
    "General",
    "Rims",
    "Photography",
    "Savings",
    "Food",
    "Supermarket",
    "Weekly House Expenses",
    "Gas",
    "Services",
    "Card Payment",
    "Card Partial Payment",
    "Others",
]

payment_methods = [
    "Cash",
    "Credit Card",
    "Transfer",
    "SINPE",
]

corrupted_transactions = []
rejected_transactions = []

# Load JSON categories file.
try:
    categories_json = json_file_reader(CAT_FILE)
    for cat in categories_json:
            name = cat.get("name")
            color = cat.get("color", "#FFFFFF")
            is_active = cat.get("is_active", True) 
            manager.add_category(name, color, is_active)
except CorruptedFileError:
    confirm = sg.popup_yes_no(
                    """The categories file is damaged and can't be read.
Save a backup copy of it before starting with a default list?
If a backup is not created, the categories file will be
replaced the next time a change is made.""",
                    title="Corrupted file",
                )
    if confirm == "Yes":
        try:
            backup_path = backup_corrupted_file(CAT_FILE)
            sg.popup(f"""Backup saved in:
{backup_path}
The app will start with a default list of categories.""")
            
        except OSError as e:
            sg.popup_error(
            f"""The backup could not be created.
Details: {e}
If you continue, the damaged file will be replaced the next time a change is made, and its data can't be recovered.""")
            
    else:
        sg.popup("""The damaged file was not backed up.
It will be replaced the next time a change is made and its data can't be recovered.""")
        
# Add categories
if not manager.get_active_categories():
    for cat in default_categories_list:
        manager.add_category(cat)

# Load existing JSON data
try:
    raw_data = json_file_reader(DB_FILE)
except CorruptedFileError:
    confirm = sg.popup_yes_no(
                    """The transactions file is damaged and can't be read.
Save a backup copy of it before starting with an empty list?
If a backup is not created, the transactions file will be
replaced the next time a change is made.""",
                    title="Corrupted file",
                )
    if confirm == "Yes":
        try:
            backup_path = backup_corrupted_file(DB_FILE)
            sg.popup(f"""Backup saved in:
{backup_path}
The app will start with no transactions.""")
            
        except OSError as e:
            sg.popup_error(
            f"""The backup could not be created.
Details: {e}
If you continue, the damaged file will be replaced the next time a change is made, and its data can't be recovered.""")
            
    else:
        sg.popup("""The damaged file was not backed up.
It will be replaced the next time a change is made and its data can't be recovered.""")
    raw_data = []


for item in raw_data:
    try:
        t = Transaction(
            date=item.get("date"),
            title=item.get("title"),
            category=manager.get_category(item.get("category")),
            transaction_type=item.get("transaction_type"),
            amount=item.get("amount"),
            payment_method=item.get("payment_method")                
        )
        manager.add_transaction(t)           

    except Exception as e:
        if isinstance(item, dict):
            date = item.get("date", "Missing date")
            title = item.get("title", "Missing title")
            description = f'{date} - {title}'
            error_text = str(e)
        else:
            description = str(item)
            error_text = "Not a valid transaction."
            
        corrupted_transactions.append(f'{description} / Error: {error_text}')
        rejected_transactions.append(item)


if corrupted_transactions:
    error_log = []
    for index, invalid_trans in enumerate(corrupted_transactions, start=1):
        error_log.append(f"-Transaction #{index} \n{invalid_trans}")

    warning = ""
    try:
        rejected = save_rejected_transactions(DB_FILE, rejected_transactions)

    except OSError as e:
        warning = f"""Unable to save the rejected transactions.
Details: {e}
They are still in the transactions file and will be lost the next time a change is made."""
    else:
        data_to_save = [t.to_dict() for t in manager.get_transactions()]
        try:
            save_to_file(DB_FILE, data_to_save)
        except OSError as e:
            warning = f"""The rejected transactions were saved in:
{rejected}
The transactions file could not be updated.
Details: {e}
They will be detected and saved again the next time the app starts."""
        else:
            warning = f"""The rejected transactions were saved in:
{rejected}
The transactions file now keeps only the valid ones."""

    sg.popup_scrolled(f"{warning}\n\n{'\n'.join(error_log)}")


def get_table_data(transactions=None):
    if transactions is None:
        transactions = manager.get_transactions()
    return [
        [
            t.date,
            t.transaction_type,
            t.category.name,
            t.title,
            f"₡{t.amount:,.2f}",
            t.payment_method,
        ]
        for t in transactions
    ]


def save_transactions_from_manager_to_file():
    temp_trans_list = [t.to_dict() for t in manager.get_transactions()]
    try:
        save_to_file(DB_FILE, temp_trans_list)
    except OSError as e:
        sg.popup_error(f"""The last change will not be kept if you close the app.
Error: {e}""")
        return False
    return True


def save_categories_from_manager_to_file():
    temp_cat_list = manager.get_all_categories_dict()
    try:
        save_to_file(CAT_FILE, temp_cat_list)
    except OSError as e:
        sg.popup_error(f"""The last change will not be kept if you close the app.
    Error: {e}""")
        return False
    return True


def open_transactions_window():
    editing_transaction = None
    active_categories_list = manager.get_active_categories()

    layout_transactions = [
        [sg.Text("Finance Tracker", font=("Helvetica", 16, "bold"))],
        # Transaction form
        [
            sg.Text("Type:"),
            sg.Radio("Income", "TYPE", key="-INCOME-", default=True),
            sg.Radio("Expense", "TYPE", key="-EXPENSE-"),
            sg.Radio("Card Payment", "TYPE", key="-CC-PAYMENT-"),
            sg.Radio("Card Partial Payment", "TYPE", key="-CC-PARTIAL-"),
        ],
        [
            sg.Text("Category:"),
            sg.Combo(
                active_categories_list,
                default_value=active_categories_list[0],
                key="-CATEGORY-",
                readonly=True,
            ),
            sg.Button("Manage Categories")
        ],
        [sg.Text("Title:"), sg.InputText(key="-TITLE-")],
        [sg.Text("Amount (₡):"), sg.InputText(key="-AMOUNT-")],
        [
            sg.Text("Payment Method:"),
            sg.Combo(
                payment_methods,
                default_value=payment_methods[0],
                key="-PAYMENT-",
                readonly=True,
            ),
        ],
        [
            sg.Text("Date (DD/MM/YYYY):"),
            sg.InputText(key="-DATE-", size=(15, 1)),
            sg.CalendarButton(
                "Choose date",
                target="-DATE-",
                format="%d/%m/%Y",
                close_when_date_chosen=True,
            ),
        ],
        # Actions buttons
        [
            sg.Button("Save Transaction", key="-SAVE-"),
            sg.Button("Clear Form", key="-CLEAR-"),
            sg.Button("Back"),
        ],
        [sg.HorizontalSeparator()],
        # Search & Filter bar
        [
            sg.Text("Search:"),
            sg.InputText(key="-SEARCH-", enable_events=True, size=(25, 1)),
        ],
        [
            sg.Text("From:"),
            sg.InputText(key="-DATE-FROM-", size=(10, 1)),
            sg.CalendarButton(
                "From",
                target="-DATE-FROM-",
                format="%d/%m/%Y",
                close_when_date_chosen=True,
            ),
            sg.Text("To:"),
            sg.InputText(key="-DATE-TO-", size=(10, 1)),
            sg.CalendarButton(
                "To",
                target="-DATE-TO-",
                format="%d/%m/%Y",
                close_when_date_chosen=True,
            ),
            sg.Button("Filter Range", key="-FILTER-DATES-"),
            sg.Button("Clear Filters", key="-CLEAR-DATES-"),
        ],
        [
            sg.Table(
                values=get_table_data(),
                headings=[
                    "Date",
                    "Type",
                    "Category",
                    "Title",
                    "Amount",
                    "Payment Method",
                ],
                auto_size_columns=False,
                col_widths=[12, 12, 18, 22, 14, 12],
                display_row_numbers=False,
                justification="left",
                key="-TABLE-",
                num_rows=8,
                enable_events=True,
                select_mode=sg.TABLE_SELECT_MODE_BROWSE,
            )
        ],
        # Selected transaction buttons
        [
            sg.Button("Edit Selected", key="-EDIT-"),
            sg.Button("Delete Selected", key="-DELETE-"),
        ],
    ]

    trans_window = sg.Window(
        "Transactions Manager", layout_transactions, modal=True
    )

    def refresh_table(search_query="", date_from_str="", date_to_str=""):
        # 1. Date Range Filter
        filtered = manager.filter_by_date(date_from_str, date_to_str)

        # 2. Text Search Filter
        if search_query:
            q = search_query.lower()
            filtered = [
                t
                for t in filtered
                if q in t.title.lower()
                or q in t.category.name.lower()
                or q in t.transaction_type.lower()
                or q in f"{t.amount:.2f}"
                or q in str(t.amount)
            ]

        trans_window["-TABLE-"].update(values=get_table_data(filtered))
        return filtered

    current_visible_transactions = manager.get_transactions()

    applied_date_from = ""
    applied_date_to = ""
    
    while True:
        event, values = trans_window.read()

        if event in (sg.WINDOW_CLOSED, "Back"):
            break

        # Manage categories
        if event == "Manage Categories":
            open_categories_window()
            active_categories_list = manager.get_active_categories()
            current_visible_transactions = refresh_table(values["-SEARCH-"].strip(), applied_date_from, applied_date_to)
            trans_window["-CATEGORY-"].update(
                values=active_categories_list,
                value=values["-CATEGORY-"] if values["-CATEGORY-"] in active_categories_list else active_categories_list[0],
            )
            
        # Real-time search
        if event == "-SEARCH-":
            current_visible_transactions = refresh_table(
                search_query=values["-SEARCH-"].strip(),
                date_from_str=applied_date_from,
                date_to_str=applied_date_to,
            )

        if event == "-FILTER-DATES-":
            
            from_val = values["-DATE-FROM-"].strip()
            to_val = values["-DATE-TO-"].strip()

            try:
                manager.filter_by_date(from_val, to_val)
                
            except ValueError as e:
                sg.popup_error(f"Error: {e}")
                continue

            applied_date_from = from_val
            applied_date_to = to_val
            current_visible_transactions = refresh_table(
                search_query=values["-SEARCH-"].strip(),
                date_from_str=applied_date_from,
                date_to_str=applied_date_to,
            )

            if not current_visible_transactions:
                sg.popup('No transactions found for the selected filters.')  

        if event == "-CLEAR-DATES-":
            trans_window["-DATE-FROM-"].update("")
            trans_window["-DATE-TO-"].update("")
            trans_window["-SEARCH-"].update("")
            applied_date_from = ""
            applied_date_to = ""
            current_visible_transactions = refresh_table(
                search_query="", date_from_str="", date_to_str=""
            )

        # Clear form
        if event == "-CLEAR-":
            editing_transaction = None
            trans_window["-TITLE-"].update("")
            trans_window["-AMOUNT-"].update("")
            trans_window["-DATE-"].update("")
            trans_window["-INCOME-"].update(True)
            trans_window["-CATEGORY-"].update(active_categories_list[0])
            trans_window["-PAYMENT-"].update(payment_methods[0])
            trans_window["-SAVE-"].update("Save Transaction")

        # Edit button
        if event == "-EDIT-":
            selected_rows = values["-TABLE-"]
            if not selected_rows:
                sg.popup_error(
                    "Please select a transaction from the table first."
                )
                continue

            row_idx = selected_rows[0]
            editing_transaction = current_visible_transactions[row_idx]

            # Load values into form
            trans_window["-TITLE-"].update(editing_transaction.title)
            trans_window["-AMOUNT-"].update(str(editing_transaction.amount))
            trans_window["-DATE-"].update(editing_transaction.date)
            trans_window["-CATEGORY-"].update(editing_transaction.category.name)
            trans_window["-PAYMENT-"].update(
                editing_transaction.payment_method
            )

            if editing_transaction.transaction_type == "Income":
                trans_window["-INCOME-"].update(True)
            elif editing_transaction.transaction_type == "Expense":
                trans_window["-EXPENSE-"].update(True)
            elif editing_transaction.transaction_type == "Card Payment":
                trans_window["-CC-PAYMENT-"].update(True)
            else:
                trans_window["-CC-PARTIAL-"].update(True)

            trans_window["-SAVE-"].update("Update Transaction")

        # Delete selected
        if event == "-DELETE-":
            selected_rows = values["-TABLE-"]
            if not selected_rows:
                sg.popup_error("Please select a transaction to delete.")
                continue

            row_idx = selected_rows[0]
            target_trans = current_visible_transactions[row_idx]

            confirm = sg.popup_yes_no(
                f"Are you sure you want to delete '{target_trans.title}'?",
                title="Confirm Delete",
            )
            if confirm == "Yes":
                manager.get_transactions().remove(target_trans)
                delete_succeeded = save_transactions_from_manager_to_file()

                if editing_transaction == target_trans:
                    editing_transaction = None
                    trans_window["-SAVE-"].update("Save Transaction")

                current_visible_transactions = refresh_table(
                    search_query=values["-SEARCH-"].strip(),
                    date_from_str=applied_date_from,
                    date_to_str=applied_date_to,
                )

                if delete_succeeded:
                    sg.popup("Deleted", "Transaction removed successfully.")

        # Save/Update
        if event == "-SAVE-":
            if values["-INCOME-"]:
                transaction_type = "Income"
            elif values["-EXPENSE-"]:
                transaction_type = "Expense"
            elif values["-CC-PAYMENT-"]:
                transaction_type = "Card Payment"
            else:
                transaction_type = "Card Partial Payment"

            title = values["-TITLE-"].strip()
            category = manager.get_category(values["-CATEGORY-"])
            amount_str = values["-AMOUNT-"].strip()
            payment_method = values["-PAYMENT-"]
            date_str = values["-DATE-"].strip()

            if not title or not amount_str or not date_str:
                sg.popup_error(
                    "Please fill in all required fields (Title, Amount, Date)."
                )
                continue

            try:
                amount = float(amount_str)
            except ValueError:
                sg.popup_error("Amount must be a valid number.")
                continue

            try:
                if editing_transaction is None:
                    new_trans = Transaction(
                            date_str, title, category, transaction_type, amount, payment_method, 
                    )
                    manager.add_transaction(new_trans)
                else:
                    editing_transaction.set_date(date_str)
                    editing_transaction.transaction_type = transaction_type
                    editing_transaction.category = category
                    editing_transaction.title = title
                    editing_transaction.amount = amount
                    editing_transaction.payment_method = payment_method

                    editing_transaction = None
                    trans_window["-SAVE-"].update("Save Transaction")

            except ValueError as err:
                # Error if future date
                sg.popup_error(str(err))
                continue

            # Save to JSON
            save_succeeded = save_transactions_from_manager_to_file()

            # Refresh table with active filters
            current_visible_transactions = refresh_table(
                search_query=values["-SEARCH-"].strip(),
                date_from_str=applied_date_from,
                date_to_str=applied_date_to,
            )

            # Clear inputs
            trans_window["-TITLE-"].update("")
            trans_window["-AMOUNT-"].update("")
            trans_window["-DATE-"].update("")

            if save_succeeded:
                sg.popup("Success", "Transaction saved successfully!")

    trans_window.close()

def open_categories_window():
    current_categories = manager.get_active_categories()
    all_categories = manager.get_all_categories_list()

    layout_categories = [
            [sg.Text("Manage Categories", font=("Helvetica", 16, "bold"))],
            [
            sg.Text("Category Name:"),
            sg.InputText(key="-CAT-NAME-", size=(20, 1)),
            sg.Button("Add", key="-BTN-ADD-"),
            ],
            [sg.HorizontalSeparator()],
            # show categories
            [
                sg.Combo(
                    all_categories,
                    default_value=all_categories[0],
                    key="-CATEGORY-",
                    readonly=True,
                    enable_events=True
                ),
                sg.Text(key="-CAT-STATUS-", size=(10, 1)),
                sg.Button("Rename", key="-BTN-RENAME-"),
                sg.Button("Disable", key="-BTN-DISABLE-"),
                sg.Button("Enable", key="-BTN-ENABLE-")
            ],
            [sg.Button("Back", key="-BTN-BACK-")]
        ]
    
    categories_window = sg.Window("Manage Categories", layout_categories, modal=True, finalize=True)

    def refresh_status(name):
        cat = manager.get_category(name)
        if cat is None:
            return
        if cat.is_active:
            status = "Active"
            text_color="green"
            disable_blocked=False
            
        else:
            status = "Disabled"
            text_color="red"
            disable_blocked=True

        categories_window["-CAT-STATUS-"].update(status, text_color=text_color)
        categories_window["-BTN-DISABLE-"].update(disabled=disable_blocked)
        categories_window["-BTN-ENABLE-"].update(disabled=not disable_blocked)

    refresh_status(all_categories[0])

    while True:
        event, values = categories_window.read()

        if event in (sg.WINDOW_CLOSED, "-BTN-BACK-"):
            break

        # 1. ADD CATEGORY
        if event == "-BTN-ADD-":
            try:
                new_cat = manager.add_category(values["-CAT-NAME-"])
            except ValueError as e:
                sg.popup_error(str(e))
                continue

            # Save to JSON
            save_cat_succeeded = save_categories_from_manager_to_file()
                
            # Update list and combo
            current_categories = manager.get_all_categories_list()
            categories_window["-CATEGORY-"].update(
                values=current_categories, value=new_cat.name
            )
            categories_window["-CAT-NAME-"].update("")
            refresh_status(new_cat.name)
            if save_cat_succeeded:
                sg.popup("Success", f"Category '{new_cat.name}' added successfully!")

        # 2. RENAME CATEGORY
        if event == "-BTN-RENAME-":
            new_name = values["-CAT-NAME-"]
            try:
                renamed_cat = manager.rename_category(values["-CATEGORY-"], new_name)
            except ValueError as e:
                sg.popup_error(str(e))
                continue
            
            # Save to JSON
            save_trans_succeeded = save_transactions_from_manager_to_file()
            save_cat_succeeded = save_categories_from_manager_to_file()

            # Refresh combo from manager
            current_categories = manager.get_all_categories_list()

            categories_window["-CATEGORY-"].update(
                values=current_categories, value=renamed_cat.name
            )
            categories_window["-CAT-NAME-"].update("")
            refresh_status(renamed_cat.name)
            if save_trans_succeeded and save_cat_succeeded:
                sg.popup("Success", f"Category updated to '{renamed_cat.name}'.")


        # 3. DISABLE CATEGORY
        if event == "-BTN-DISABLE-":
            current_categories = manager.get_active_categories()
            selected_cat = values["-CATEGORY-"]

            if not selected_cat:
                sg.popup_error("Please select a category to disable.")
                continue
            
            if len(current_categories) <= 1:
                sg.popup_error("At least one category must remain.")
                continue
            
            confirm = sg.popup_yes_no(
                f"Are you sure you want to disable '{selected_cat}'?",
                title="Confirm disable",
            )
            
            if confirm == "Yes":
                try:
                    manager.deactivate_category(selected_cat)
                except ValueError as e:
                    sg.popup_error(str(e))
                    continue
                current_categories = manager.get_all_categories_list()
                new_default = selected_cat

                # Save to JSON
                save_cat_succeeded = save_categories_from_manager_to_file()

                categories_window["-CATEGORY-"].update(
                    values=current_categories, value=new_default
                )
                refresh_status(selected_cat)
                if save_cat_succeeded:
                    sg.popup("Success", f"Category '{selected_cat}' disabled.")

        # 4. ENABLE CATEGORY
        if event == "-BTN-ENABLE-":
            current_categories = manager.get_active_categories()
            selected_cat = values["-CATEGORY-"]

            if not selected_cat:
                sg.popup_error("Please select a category to enable.")
                continue

            confirm = sg.popup_yes_no(
                f"Are you sure you want to enable '{selected_cat}'?",
                title="Confirm enable",
            )
            
            if confirm == "Yes":
                try:
                    manager.activate_category(selected_cat)
                except ValueError as e:
                    sg.popup_error(str(e))
                    continue
                
                current_categories = manager.get_all_categories_list()
                new_default = selected_cat

                # Save to JSON
                save_cat_succeeded = save_categories_from_manager_to_file()

                categories_window["-CATEGORY-"].update(
                    values=current_categories, value=new_default
                )
                refresh_status(selected_cat)
                if save_cat_succeeded:
                    sg.popup("Success", f"Category '{selected_cat}' enabled.")

        if event == "-CATEGORY-":
            refresh_status(values["-CATEGORY-"])

    categories_window.close()

def open_metrics_window():
    layout_metrics = [
        [sg.Text("Metrics Viewer", font=("Helvetica", 16, "bold"))],
        # Date Filter Row
        [
            sg.Text("From:"),
            sg.InputText(key="-M-DATE-FROM-", size=(12, 1)),
            sg.CalendarButton(
                "From",
                target="-M-DATE-FROM-",
                format="%d/%m/%Y",
                close_when_date_chosen=True,
            ),
            sg.Text("To:"),
            sg.InputText(key="-M-DATE-TO-", size=(12, 1)),
            sg.CalendarButton(
                "To",
                target="-M-DATE-TO-",
                format="%d/%m/%Y",
                close_when_date_chosen=True,
            ),
        ],
        [sg.HorizontalSeparator()],
        # Metric Selector Buttons
        [
            sg.Button("Summary", key="-BTN-SUMMARY-"),
            sg.Button("Expenses by Category", key="-BTN-EXP-CAT-"),
            sg.Button("Incomes by Category", key="-BTN-INC-CAT-"),
        ],
        # Dynamic Table
        [
            sg.Table(
                values=[],
                headings=["Category", "Amount"],
                auto_size_columns=True,
                justification="left",
                key="-METRICS-TABLE-",
                num_rows=10,
                expand_x=True,
            )
        ],
        [
            sg.Button("Export to CSV", key="-EXPORT_CSV-"),
            sg.Button("Back"),
        ],
    ]

    metrics_window = sg.Window("Metrics Viewer", layout_metrics, modal=True)

    def get_metrics_or_none(metrics_method, date_from, date_to):
        try:
            results = metrics_method(date_from, date_to)
            return results
        
        except ValueError as e:
            sg.popup_error(f"Error: {e}")
            return None

    def export_table_to_csv(default_filename, headers, rows):

        file_path = sg.popup_get_file(
            "Save report as...",
            save_as=True,
            default_extension=".csv",
            file_types=(("CSV File", "*.csv"), ("All files", "*.*")),
            default_path=f"{default_filename}.csv",
        )

        if file_path:
            try:
                with open(
                    file_path, mode="w", newline="", encoding="utf-8-sig"
                ) as file:
                    writer = csv.writer(file)
                    if headers:
                        writer.writerow(headers)
                    writer.writerows(rows)

                sg.popup(
                    "File exported successfully",
                    f"Saved in:\n{file_path}",
                    title="Success!",
                )
            except Exception as e:
                sg.popup_error(
                    f"There was an error saving the file:\n{e}", title="Error"
                )

    while True:
        event, values = metrics_window.read()

        if event in (sg.WINDOW_CLOSED, "Back"):
            break

        d_from = values["-M-DATE-FROM-"].strip()
        d_to = values["-M-DATE-TO-"].strip()

        if event == "-BTN-SUMMARY-":
            metrics_data = get_metrics_or_none(manager.get_summary_metrics, d_from, d_to)
            if metrics_data is None:
                continue
            metrics_window["-METRICS-TABLE-"].update(
                values=metrics_data
            )

        if event == "-BTN-EXP-CAT-":
            metrics_data = get_metrics_or_none(manager.get_expenses_by_category, d_from, d_to)
            if metrics_data is None:
                continue
            metrics_window["-METRICS-TABLE-"].update(
                values=metrics_data
            )

        if event == "-BTN-INC-CAT-":
            metrics_data = get_metrics_or_none(manager.get_income_by_category, d_from, d_to)
            if metrics_data is None:
                continue
            metrics_window["-METRICS-TABLE-"].update(
                values=metrics_data
            )

        if event == "-EXPORT_CSV-":
            headers = ["Date", "Title", "Category", "Transaction Type", "Amount (₡)", "Payment Method"]
            
            transactions = manager.get_transactions()
            transactions_list = []
            if transactions:
                for t in transactions:
                    row = t.date, t.title, t.category.name, t.transaction_type, t.amount, t.payment_method
                    transactions_list.append(row)
            else:
                sg.popup("No data to export.", title="Empty Table")
            

            # Totals
            spacer = []
            block_title = ["Totals:"]
            totals = manager.get_summary_metrics()

            transactions_list.extend([spacer, block_title])
            transactions_list.extend(totals)

            filename = "transactions_report"
            export_table_to_csv(filename, headers, transactions_list)

    metrics_window.close()


# Layout and main menu loop
layout_menu = [
    [sg.Text("Finance System", font=("Helvetica", 16, "bold"))],
    [sg.Button("Transactions"), sg.Button("Metrics")],
    [sg.Button("Exit")],
]

main_window = sg.Window("Main Menu", layout_menu)

while True:
    event, values = main_window.read()

    if event in (sg.WINDOW_CLOSED, "Exit"):
        break

    if event == "Transactions":
        open_transactions_window()

    if event == "Metrics":
        open_metrics_window()

main_window.close()