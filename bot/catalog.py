WAITING_FOR_PIZZA_TYPE = "waiting_for_pizza_type"
WAITING_FOR_PIZZA_SIZE = "waiting_for_pizza_size"
WAITING_FOR_DRINK = "waiting_for_drink"
FINISHED = "finished"

PIZZA_PROMPT = "Выберите пиццу"
SIZE_PROMPT = "Выберите размер"
DRINK_PROMPT = "Выберите напиток"

PIZZAS: tuple[tuple[str, str], ...] = (
    ("margherita", "Маргарита"),
    ("pepperoni", "Пепперони"),
    ("four_cheese", "Четыре сыра"),
    ("hawaiian", "Гавайская"),
    ("napoletano", "Неаполетано"),
)

SIZES: tuple[tuple[str, str], ...] = (
    ("small", "Маленькая (25 см)"),
    ("medium", "Средняя (33 см)"),
    ("large", "Большая (40 см)"),
)

DRINKS: tuple[tuple[str, str], ...] = (
    ("juice", "Сок"),
    ("mors", "Морс"),
    ("tea", "Чай"),
    ("cola", "Кола"),
    ("none", "Без напитка"),
)


def inline_keyboard(
    options: tuple[tuple[str, str], ...],
) -> dict[str, list[list[dict[str, str]]]]:
    return {
        "inline_keyboard": [
            [{"text": label, "callback_data": callback_data}]
            for callback_data, label in options
        ]
    }


def choice(
    options: tuple[tuple[str, str], ...],
    callback_data: str | None,
) -> str | None:
    if callback_data is None:
        return None
    for value, _label in options:
        if callback_data == value:
            return value
    return None


def label(options: tuple[tuple[str, str], ...], value: str) -> str:
    for callback_data, button_label in options:
        if callback_data == value:
            return button_label
    raise ValueError(f"Unknown catalog value: {value}")


def menu_for_state(
    state: str | None,
) -> tuple[str, tuple[tuple[str, str], ...]] | None:
    if state == WAITING_FOR_PIZZA_TYPE:
        return PIZZA_PROMPT, PIZZAS
    if state == WAITING_FOR_PIZZA_SIZE:
        return SIZE_PROMPT, SIZES
    if state == WAITING_FOR_DRINK:
        return DRINK_PROMPT, DRINKS
    return None


def format_order(order: dict[str, str]) -> str:
    return (
        "Ваш заказ:\n"
        f"Пицца: {label(PIZZAS, order['type'])}\n"
        f"Размер: {label(SIZES, order['size'])}\n"
        f"Напиток: {label(DRINKS, order['drink'])}"
    )
