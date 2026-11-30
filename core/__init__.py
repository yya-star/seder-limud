"""The bottom layer, shared by every part of the add-on.

    config       settings (register / cfg / set_cfg), cached, with migrations
    errors       the error log: log_error, @guard, guarded()
    hooks        connecting to Anki's hooks without ever breaking Anki
    features     the parts of the add-on, each one can be turned off
    menu         the "סדר לימוד" menu; each part adds its own items
    day          what "today" is, and answers per day
    qt           lazy(), rtl()
    diagnostics  the "יומן תקלות" window

Nothing in core imports a part (schedule/, places/ …); parts import core.
"""
