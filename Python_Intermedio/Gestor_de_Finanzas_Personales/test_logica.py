import pytest
import re
import json
from data import json_file_reader, CorruptedFileError
from datetime import datetime
from models import Category, Transaction, FinanceManager

# Fixtures

@pytest.fixture
def empty_manager():
    fm = FinanceManager()
    categories = ["Food", "Savings", "General", "Salary", "Services"]
    for cat in categories:
        fm.add_category(cat)
    return fm


@pytest.fixture
def populated_manager(empty_manager):
    fm = empty_manager
    
    # Test transactions
    cat1 = fm.get_category("Salary")
    cat2 = fm.get_category("Food")
    cat3 = fm.get_category("Savings")
    cat4 = fm.get_category("Services")
    cat5 = fm.get_category("General")

    t1 = Transaction("01/01/2026", "Salario Enero", cat1, "Income", 1000000, "Transfer")
    t2 = Transaction("20/01/2026", "Supermercado", cat2, "Expense", 150000, "Credit Card")
    t3 = Transaction("31/01/2026", "Ahorro Quincenal", cat3, "Expense", 100000, "Transfer")
    t4 = Transaction("05/02/2026", "Luz y Agua", cat4, "Expense", 45000, "SINPE")
    t5 = Transaction("10/02/2026", "Pago Tarjeta", cat5, "Card Payment", 50000, "Transfer")
    
    fm.add_transaction(t1)
    fm.add_transaction(t2)
    fm.add_transaction(t3)
    fm.add_transaction(t4)
    fm.add_transaction(t5)
    
    return fm


# Transactions tests

def test_transaction_initialization():
    cat = Category("Food")
    t = Transaction("12/03/2026", "Almuerzo", cat, "Expense", 5000.0, "Cash")
    assert t.transaction_type == "Expense"
    assert t.amount == 5000.0
    assert t.month == 3
    assert t.year == 2026


def test_creating_a_transaction_stores_the_category_object():
    cat = Category("Food")
    t = Transaction("12/03/2026", "Almuerzo", cat, "Expense", 5000.0, "Cash")

    assert t.category is cat


def test_creating_a_transaction_fails_with_no_category():
    with pytest.raises(ValueError, match=re.escape("A category must be a Category object")):
        Transaction("12/03/2026", "Almuerzo", None, "Expense", 5000.0, "Cash")


def test_creating_a_transaction_fails_with_a_text_category():
    with pytest.raises(ValueError, match=re.escape("A category must be a Category object")):
        Transaction("12/03/2026", "Almuerzo", "Food", "Expense", 5000.0, "Cash")
    

def test_transaction_to_dict_writes_the_category_name_as_text():
    cat = Category('Food')
    t = Transaction("12/03/2026", "Almuerzo", cat, "Expense", 5000.0, "Cash")
    result = t.to_dict()

    assert result['category'] == "Food"


def test_reading_a_missing_transactions_file_returns_an_empty_list(tmp_path):
    test_file = tmp_path / "transactions"

    transactions = json_file_reader(test_file)

    assert transactions == []


def test_reading_a_corrupted_transactions_file_raises_a_corrupted_file_error(tmp_path):
    test_file = tmp_path / "transactions"

    test_file.write_text('[{"date": "12/03/2026", "title": "Almu',
        encoding="utf-8")

    with pytest.raises(CorruptedFileError,  match=re.escape("The transactions file is corrupted.")):
        json_file_reader(test_file)


def test_reading_a_transactions_file_that_is_not_a_list_raises_a_corrupted_file_error(tmp_path):
    test_file = tmp_path / "transactions"
    
    test_file.write_text('{"date": "12/03/2026", "title": "Almuerzo"}',
        encoding="utf-8")

    with pytest.raises(CorruptedFileError,  match=re.escape("The transactions file is corrupted.")):
        json_file_reader(test_file)


def test_reading_a_valid_transactions_file_returns_its_transactions(tmp_path):
    test_file = tmp_path / "transactions"
    expected_transactions = [
        {"date": "12/03/2026", "title": "Almuerzo"},
        {"date": "10/05/2026", "title": "Gasolina"},
    ]
    test_file.write_text(json.dumps(expected_transactions), encoding="utf-8")

    transactions = json_file_reader(test_file)

    assert transactions == expected_transactions
    

def test_transaction_set_date_updates_month_and_year():
    cat = Category("Food")
    t = Transaction("12/03/2026", "Almuerzo", cat, "Expense", 5000.0, "Cash")
    t.set_date("01/11/2025")
    
    assert t.date == "01/11/2025"
    assert t.month == 11
    assert t.year == 2025


def test_creating_a_transaction_fails_with_an_invalid_date():
    with pytest.raises(ValueError,  match=re.escape("Invalid date format. Please use DD/MM/YYYY.")):
        cat = Category("Food")
        Transaction("invalid date", "Almuerzo", cat, "Expense", 5000.0, "Cash")

# Finance Manager tests

def test_adding_a_valid_category_returns_the_category():
    fm = FinanceManager()
    new_cat = fm.add_category('food')

    assert new_cat.name == 'Food'


def test_adding_a_category_fails_with_empty_name():
    fm = FinanceManager()
    
    with pytest.raises(ValueError,  match=re.escape("Category name cannot be empty.")):
        fm.add_category('')


def test_adding_a_category_fails_with_only_spaces():
    fm = FinanceManager()
        
    with pytest.raises(ValueError,  match=re.escape("Category name cannot be empty.")):
        fm.add_category(' ')


def test_adding_a_duplicated_category_with_caps_informs_the_category_already_exists():
    fm = FinanceManager()
    fm.add_category('food')

    with pytest.raises(ValueError,  match=re.escape("Category 'Food' already exists.")):
        fm.add_category("FOOD")


def test_adding_a_duplicated_category_with_caps_protects_the_dictionary():
    fm = FinanceManager()
    new_cat = fm.add_category('food')

    with pytest.raises(ValueError):
        fm.add_category("FOOD")

    existing_cat = fm.get_category('Food')

    assert len(fm.list_of_categories) == 1
    assert existing_cat is new_cat


def test_getting_an_existing_category_returns_the_category():
    fm = FinanceManager()
    fm.add_category('food')
    fm.add_category('gas')

    cat_object = fm.get_category("gas")

    assert cat_object is not None
    assert cat_object.name == 'Gas'


def test_getting_an_undefined_category_returns_none():
    fm = FinanceManager()
    fm.add_category('food')

    cat_object = fm.get_category("Pizza")
    
    assert cat_object is None
    

def test_getting_a_category_with_caps_and_spaces_returns_the_category():
    fm = FinanceManager()
    fm.add_category('food')
    fm.add_category('gas')

    cat_object = fm.get_category("   GAS  ")

    assert cat_object is not None
    assert cat_object.name == 'Gas'


def test_add_transaction_without_categories():
    fm = FinanceManager()
    cat = Category("Salary")
    t = Transaction("01/01/2026", "Pago", cat, "Income", 1000, "Cash")

    with pytest.raises(ValueError, match=re.escape("No categories available.")):
        fm.add_transaction(t)


def test_a_new_category_is_active():
    cat = Category("Food")
    
    assert cat.is_active is True


def test_category_to_dict_includes_its_active_state():
    cat = Category('Food', is_active = False)
    result = cat.to_dict()

    assert result['is_active'] is False


def test_deactivating_a_category_keeps_it_in_the_manager():
    fm = FinanceManager()
    cat = fm.add_category("Salary")

    fm.deactivate_category("Salary")

    assert cat.is_active is False
    assert fm.get_category("Salary") is cat


def test_deactivating_an_undefined_category_raises_a_value_error():

    fm = FinanceManager()
    fm.add_category("Salary")

    with pytest.raises(ValueError, match=re.escape("Category does not exist.")):
        fm.deactivate_category("Food")


def test_deactivating_a_category_keeps_the_category_of_its_transactions():
    fm = FinanceManager()
    cat = fm.add_category("Salary")
    t = Transaction("01/01/2026", "Pago", cat, "Income", 1000, "Cash")
    fm.add_transaction(t)

    fm.deactivate_category("Salary")

    assert t.category is cat
    assert t in fm.list_of_transactions


def test_renaming_a_category_updates_the_manager_lookup():
    fm = FinanceManager()
    cat = fm.add_category("Salary")

    fm.rename_category("Salary", "Food")

    assert fm.get_category("Food") is cat
    assert fm.get_category("Salary") is None
    assert cat.name == "Food"


def test_filter_by_date(populated_manager):
    # Filter only Jan 2026
    jan_transactions = populated_manager.filter_by_date("01/01/2026", "31/01/2026")
    assert len(jan_transactions) == 3
    
    # Filter only Feb
    feb_transactions = populated_manager.filter_by_date("01/02/2026", "28/02/2026")
    assert len(feb_transactions) == 2


@pytest.mark.parametrize("date_from, date_to", [("01/01/2026", ""), ("", "01/01/2026")])
def test_filtering_by_date_with_only_one_date_raises_a_value_error(populated_manager, date_from, date_to):
    
    with pytest.raises(ValueError, match=re.escape("Please enter both dates.")):
        populated_manager.filter_by_date(date_from, date_to)


@pytest.mark.parametrize("date_from, date_to", [("01/01/2026", "hola"), ("hola", "01/01/2026")])
def test_filtering_by_date_with_an_invalid_date_format_raises_a_value_error(populated_manager, date_from, date_to):

    with pytest.raises(ValueError, match=re.escape("Please enter valid dates.")):
        populated_manager.filter_by_date(date_from, date_to)


def test_filtering_by_date_with_the_start_after_the_end_raises_a_value_error(populated_manager):

    with pytest.raises(ValueError, match=re.escape("Date from could not be after the date to.")):
        populated_manager.filter_by_date("01/04/2026", "01/01/2026")


def test_filtering_by_date_with_the_same_start_and_end_returns_that_days_transactions(populated_manager):
    result = populated_manager.filter_by_date("01/01/2026", "01/01/2026")
    assert len(result) == 1
    assert result[0].title == "Salario Enero"
    


def test_filtering_by_date_with_no_matching_transactions_returns_an_empty_list(populated_manager):
    result = populated_manager.filter_by_date("01/03/2026", "31/03/2026")
    assert result == []


def test_get_summary_metrics_without_filter(populated_manager):
    metrics = populated_manager.get_summary_metrics()
    metrics_dict = dict(metrics)
    
    assert metrics_dict["Total Income"] == "₡1,000,000.00"
    assert metrics_dict["Total Expenses"] == "₡195,000.00"  # 150,000 (Food) + 45,000 (Services)
    assert metrics_dict["Savings"] == "₡100,000.00"
    assert metrics_dict["Card Payments"] == "₡50,000.00"
    assert metrics_dict["Net Balance"] == "₡705,000.00"  # 1,000,000 - 195,000 - 100,000


def test_get_summary_metrics_with_date_filter(populated_manager):
    metrics = populated_manager.get_summary_metrics("01/01/2026", "31/01/2026")
    metrics_dict = dict(metrics)
    
    assert metrics_dict["Total Income"] == "₡1,000,000.00"
    assert metrics_dict["Total Expenses"] == "₡150,000.00"
    assert metrics_dict["Savings"] == "₡100,000.00"
    assert metrics_dict["Net Balance"] == "₡750,000.00"


def test_get_expenses_by_category(populated_manager):
    expenses = populated_manager.get_expenses_by_category()
    exp_dict = dict(expenses)
    
    assert "Food" in exp_dict
    assert exp_dict["Food"] == "₡150,000.00"
    assert "Services" in exp_dict
    assert exp_dict["Services"] == "₡45,000.00"
    assert "Savings" not in exp_dict 


def test_get_income_by_category(populated_manager):
    incomes = populated_manager.get_income_by_category()
    inc_dict = dict(incomes)
    
    assert "Salary" in inc_dict
    assert inc_dict["Salary"] == "₡1,000,000.00"