import datetime
def check(h_deb, h_fin, o_deb, o_fin):
    if not (h_fin <= o_deb or h_deb >= o_fin):
        return True # CONFLICT
    return False

# existing: 08:00 to 10:00
o_deb = datetime.time(8, 0)
o_fin = datetime.time(10, 0)

# new: 10:00 to 12:00
h_deb = datetime.time(10, 0)
h_fin = datetime.time(12, 0)
print("10:00 to 12:00 conflict:", check(h_deb, h_fin, o_deb, o_fin))

# new: 10:05 to 12:00
h_deb = datetime.time(10, 5)
h_fin = datetime.time(12, 0)
print("10:05 to 12:00 conflict:", check(h_deb, h_fin, o_deb, o_fin))
