from app.currency_utils import as_money, round_rupees


def balances_for(expenses, members):
    balances = {member: 0.0 for member in members}
    for expense in expenses:
        amount = round_rupees(expense["amount"])
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] = round(balances[expense["payer"]] + amount, 2)
        if float(amount).is_integer():
            whole = int(amount)
            base, leftovers = divmod(whole, len(participants))
            for index, person in enumerate(participants):
                share = base + (1 if index < leftovers else 0)
                balances[person] = round(balances[person] - share, 2)
        else:
            paise = round(amount * 100)
            base, leftovers = divmod(paise, len(participants))
            for index, person in enumerate(participants):
                share = round((base + (1 if index < leftovers else 0)) / 100, 2)
                balances[person] = round(balances[person] - share, 2)
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = [(round(-balances[name], 2), name) for name in members if balances[name] < -0.001]
    creditors = [(round(balances[name], 2), name) for name in members if balances[name] > 0.001]
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = round(min(owed, due), 2)
        rendered = as_money(paid)
        if not isinstance(rendered, str):
            rendered = f"{rendered:.2f}"
        transfers.append({"from": debtor, "to": creditor, "amount": rendered})
        owed = round(owed - paid, 2)
        due = round(due - paid, 2)
        debtors[i] = (owed, debtor)
        creditors[j] = (due, creditor)
        if owed <= 0:
            i += 1
        if due <= 0:
            j += 1
    return transfers
