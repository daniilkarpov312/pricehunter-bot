from aiogram.fsm.state import State, StatesGroup


class SearchStates(StatesGroup):
    waiting_for_query = State()


class SaveLinkStates(StatesGroup):
    waiting_for_link = State()


class DeleteAccountStates(StatesGroup):
    waiting_for_confirmation = State()
