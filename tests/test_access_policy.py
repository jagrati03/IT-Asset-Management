from services.auth import READ_ROLES, WRITE_ROLES, ROLES

def test_role_sets_are_consistent():
    assert WRITE_ROLES == {"Administrator", "IT Staff"}
    assert READ_ROLES == set(ROLES)
    assert WRITE_ROLES <= READ_ROLES
