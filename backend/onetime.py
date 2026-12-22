from database.schema import init_db
from database.address_list import add_address

init_db()

add_address(
    "jirimdev@gmail.com", "22", "1"
)