from datetime import datetime

class Category:
    def __init__(self, name: str, color: str = "#FFFFFF", is_active: bool = True):
            
        self.name = self.normalize_name(name)
        self.color = color
        self.is_active = is_active


    def __str__(self):
        return self.name


    def __repr__(self):
        return f"{self.name}, Color: {self.color}"


    def to_dict(self):
        return {
            "name": self.name,
            "color": self.color,
            "is_active": self.is_active
        }


    @staticmethod
    def normalize_name(name):
        if not name or not name.strip():
            raise ValueError("Category name cannot be empty.")
        return name.strip().title()


class Transaction:
    def __init__(self, date: str, title, category: Category, transaction_type: str, amount: float, payment_method):
        if not isinstance(category, Category):
            raise ValueError("A category must be a Category object") 
        self.set_date(date)
        self.title = title
        self.category = category
        self.transaction_type = transaction_type
        self.amount = amount
        self.payment_method = payment_method


    def __str__(self):
            return self.name

    
    def set_date(self, date_str: str):
        if not date_str or not date_str.strip():
            raise ValueError("Date cannot be empty.")

        try:
            dat_obj = datetime.strptime(date_str.strip(), "%d/%m/%Y")
        except ValueError:
            raise ValueError("Invalid date format. Please use DD/MM/YYYY.")

        if dat_obj.date() > datetime.now().date():
            raise ValueError("Future dates are not allowed.")

        self.date = date_str.strip()
        self.month = dat_obj.month
        self.year = dat_obj.year


    def to_dict(self):
        return {
            "date": self.date,
            "title": self.title,
            "category": self.category.name,
            "transaction_type": self.transaction_type,
            "amount": self.amount,
            "payment_method": self.payment_method
        }


    def __repr__(self):
        # Defines the transactions inside a list.
        return f"Transaction({self.date}, {self.title}, {self.category}, {self.transaction_type}, ₡{self.amount:,.2f}, {self.payment_method})"


class FinanceManager:
    def __init__(self):
        self.list_of_transactions = []
        self.list_of_categories = {}

    def add_category(self, name, color: str = "#FFFFFF", is_active: bool = True):
        new_category = Category(name)
        key = new_category.name.lower()
        if key in self.list_of_categories:
            raise ValueError(f"Category '{self.list_of_categories[key]}' already exists.")
        self.list_of_categories[key] = new_category
        new_category.color = color
        new_category.is_active = is_active
        return new_category


    def get_category(self, name):
        clean_name = name.strip().lower()
        if clean_name in self.list_of_categories:
            return self.list_of_categories[clean_name]
        return None


    def get_active_categories(self):
        active_categories = []
        for cat in self.list_of_categories.values():
            if cat.is_active:
                active_categories.append(cat.name)
        return active_categories
    

    def get_all_categories_dict(self):
        temp_cat_list = []
        for cat in self.list_of_categories.values():
            temp_cat_list.append(cat.to_dict())
        return temp_cat_list


    def get_all_categories_list(self):
        temp_cat_list = []
        for cat in self.list_of_categories.values():
            temp_cat_list.append(cat.name)
        return temp_cat_list

    
    def deactivate_category(self, name):
        cat = self.get_category(name)
        if cat is None:
            raise ValueError("Category does not exist.")
        cat.is_active = False


    def activate_category(self, name):
            cat = self.get_category(name)
            if cat is None:
                raise ValueError("Category does not exist.")
            cat.is_active = True


    def rename_category(self, name, new_name):
        cat = self.get_category(name)
        if cat is None:
            raise ValueError("Category does not exist.")

        clean_name = Category.normalize_name(new_name)
        old_key = cat.name.lower()
        new_key = clean_name.lower()
        if new_key in self.list_of_categories:
            raise ValueError(f"Category '{self.list_of_categories[new_key]}' already exists.")
        cat.name = clean_name
        
        self.list_of_categories[new_key] = cat
        self.list_of_categories.pop(old_key)
        return cat


    def add_transaction(self, transaction):
        if not self.list_of_categories:
            raise ValueError("No categories available.")
        self.list_of_transactions.append(transaction)


    def get_transactions(self):
        return self.list_of_transactions


    def get_income_db(self):
        return [t for t in self.list_of_transactions if t.transaction_type.lower() == "income"]


    def get_total_balance(self):
        if not self.list_of_transactions:
            return 0.0
        
        total_income = sum(t.amount for t in self.get_income_db())
        total_expense = sum(t.amount for t in self.list_of_transactions if t.transaction_type.lower() != "income")
        return total_income - total_expense


    def get_savings_db(self):
        return [
            t for t in self.list_of_transactions 
            if t.transaction_type.lower() == "expense" and t.category.name.lower() == "savings"
        ]


    def get_savings_total(self):
        return sum(t.amount for t in self.get_savings_db())


    def get_expenses_db(self):
        return [
            t for t in self.list_of_transactions 
            if t.transaction_type.lower() == "expense" and t.category.name.lower() != "savings"
        ]


    def get_cc_db(self):
        return [
            t for t in self.list_of_transactions 
            if t.transaction_type.lower() in ["card payment", "card partial payment"] 
            or t.payment_method.lower() == "credit card"
        ]


    def get_credit_card_summary(self):
        cc_expenses = sum(
            t.amount for t in self.list_of_transactions 
            if t.payment_method.lower() == "credit card" and t.transaction_type.lower() == "expense"
        )
        cc_payments = sum(
            t.amount for t in self.list_of_transactions 
            if t.transaction_type.lower() in ["card partial payment", "card payment"] or t.category.name.lower() == "credit card"
        )
        
        return {
            "total_charged": cc_expenses,
            "total_reimbursed": cc_payments,
            "net_debt": cc_expenses - cc_payments
        }


    def get_monthly_summary(self, month, year):
        trans_month = [t for t in self.list_of_transactions if t.month == month and t.year == year]
        
        income = sum(t.amount for t in trans_month if t.transaction_type.lower() == "income")
        expense = sum(t.amount for t in trans_month if t.transaction_type.lower() == "expense" and t.category.name.lower() != "savings")
        savings = sum(t.amount for t in trans_month if t.category.name.lower() == "savings")
        
        return {
            "income": income,
            "total_expenses": expense,
            "savings": savings,
            "balance": income - expense - savings
        }

    # --- Métodos de Métricas para la GUI ---

    def filter_by_date(self, date_from_str="", date_to_str=""):
        if not date_from_str and not date_to_str:
            return self.list_of_transactions
        elif not date_from_str or not date_to_str:
            raise ValueError('Please enter both dates.') 
        try:
            d_start = datetime.strptime(date_from_str, "%d/%m/%Y")
            d_end = datetime.strptime(date_to_str, "%d/%m/%Y")
            
        except ValueError as e:
            raise ValueError('Please enter valid dates.') from e

        if d_start > d_end:
            raise ValueError('Date from could not be after the date to.')
        
        filtered = []
        for t in self.list_of_transactions:
            t_date = datetime.strptime(t.date, "%d/%m/%Y")
            if d_start <= t_date <= d_end:
                filtered.append(t)
        return filtered

    def get_summary_metrics(self, date_from_str="", date_to_str=""):
        transactions = self.filter_by_date(date_from_str, date_to_str)
        
        income = sum(t.amount for t in transactions if t.transaction_type.lower() == "income")
        expenses = sum(t.amount for t in transactions if t.transaction_type.lower() == "expense" and t.category.name.lower() != "savings")
        savings = sum(t.amount for t in transactions if t.category.name.lower() == "savings")
        cc_payments = sum(t.amount for t in transactions if t.transaction_type.lower() in ["card payment", "card partial payment"])

        return [
            ["Total Income", f"₡{income:,.2f}"],
            ["Total Expenses", f"₡{expenses:,.2f}"],
            ["Savings", f"₡{savings:,.2f}"],
            ["Card Payments", f"₡{cc_payments:,.2f}"],
            ["Net Balance", f"₡{(income - expenses - savings):,.2f}"]
        ]


    def get_expenses_by_category(self, date_from_str="", date_to_str=""):
        transactions = self.filter_by_date(date_from_str, date_to_str)
        totals = {}
        for t in transactions:
            if t.transaction_type.lower() == "expense" and t.category.name.lower() != "savings":
                totals[t.category.name] = totals.get(t.category.name, 0.0) + t.amount
        
        results = [[cat, f"₡{amt:,.2f}"] for cat, amt in sorted(totals.items(), key=lambda x: x[1], reverse=True)]
        if totals:
            total_sum = sum(totals.values())
            results.append(["TOTAL", f"₡{total_sum:,.2f}"])
        
        return results


    def get_income_by_category(self, date_from_str="", date_to_str=""):
        transactions = self.filter_by_date(date_from_str, date_to_str)
        totals = {}
        for t in transactions:
            if t.transaction_type.lower() == "income":
                totals[t.category.name] = totals.get(t.category.name, 0.0) + t.amount
        
        results = [[cat, f"₡{amt:,.2f}"] for cat, amt in sorted(totals.items(), key=lambda x: x[1], reverse=True)]
        if totals:
            total_sum = sum(totals.values())
            results.append(["TOTAL", f"₡{total_sum:,.2f}"])
        
        return results