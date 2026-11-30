"""Changing deck options presets the way Anki's own options screen does.

Anki keeps a deck's scheduling settings in an options preset, which several decks
may share. Every change here goes through update_deck_configs – the same
operation as the options screen – so switching FSRS on/off, limits and undo all
behave as in Anki.

    update(parent, did, change, own_preset=False, children=False, fsrs=None,
           change_others=None, on_done=None)

change(conf) edits the deck's preset config (the protobuf DeckConfig.Config);
change_others(conf), if given, edits every other preset too (e.g. Easy Days,
which are kept the same everywhere).
"""

from __future__ import annotations

from typing import Any, Callable

from ..core.qt import mw as _mw

Change = Callable[[Any], None]


def configs_for(did: int) -> Any:
    return _mw().col.decks.get_deck_configs_for_update(did)


def current_of(data: Any) -> Any:
    """The preset (with its use count) of the deck the data was read for."""
    cid = data.current_deck.config_id
    return next((c for c in data.all_config if c.config.id == cid), data.all_config[0])


def current_config(did: int) -> Any:
    """The deck's preset config (DeckConfig.Config), read-only."""
    return current_of(configs_for(did)).config.config


def sharing_decks(did: int) -> list[tuple[int, str]]:
    """Other (normal) decks that use the same preset as this deck."""
    col = _mw().col
    conf_id = col.decks.config_dict_for_deck_id(did)["id"]
    out = []
    for d in col.decks.all_names_and_ids(include_filtered=False):
        if d.id != did and col.decks.config_dict_for_deck_id(d.id)["id"] == conf_id:
            out.append((d.id, d.name))
    return out


def _request_type() -> Any:
    """The request message. Its name differs between Anki builds, so look in the
    protobuf module first and fall back to anki.decks."""
    from anki import deck_config_pb2 as pb

    req = getattr(pb, "UpdateDeckConfigsRequest", None)
    if req is None:
        from anki import decks

        req = getattr(decks, "UpdateDeckConfigs")
    return req


def _mode_value(req_type: Any, children: bool) -> int | None:
    """The "mode" enum value, read from the message itself (some builds don't export
    UpdateDeckConfigsMode). None if this build has no mode field."""
    field = req_type.DESCRIPTOR.fields_by_name.get("mode")
    if field is None or field.enum_type is None:
        return None
    name = "UPDATE_DECK_CONFIGS_MODE_APPLY_TO_CHILDREN" if children else "UPDATE_DECK_CONFIGS_MODE_NORMAL"
    value = field.enum_type.values_by_name.get(name)
    return value.number if value is not None else 0


def build_request(did: int, change: Change, own_preset: bool = False, children: bool = False,
                  fsrs: bool | None = None, change_others: Change | None = None,
                  own_name: str = "") -> Any:
    data = configs_for(did)
    cur = current_of(data)
    configs = []
    for c in data.all_config:
        if c.config.id == cur.config.id and not own_preset:
            continue  # replaced by `target` below
        o = type(c.config)()
        o.CopyFrom(c.config)
        if change_others:
            change_others(o.config)
        configs.append(o)
    target = type(cur.config)()
    target.CopyFrom(cur.config)
    if own_preset:
        target.id = 0  # a new preset, for this deck only
        target.name = own_name or f"{cur.config.name} – {did}"
    if change_others:
        change_others(target.config)
    change(target.config)
    req_type = _request_type()
    fields = req_type.DESCRIPTOR.fields_by_name
    values: dict[str, Any] = {
        "target_deck_id": did,
        "configs": configs + [target],
        "card_state_customizer": getattr(data, "card_state_customizer", ""),
        "limits": data.current_deck.limits,
        "new_cards_ignore_review_limit": getattr(data, "new_cards_ignore_review_limit", False),
        "apply_all_parent_limits": getattr(data, "apply_all_parent_limits", False),
        "fsrs": data.fsrs if fsrs is None else fsrs,
        "fsrs_reschedule": False,
        "fsrs_health_check": getattr(data, "fsrs_health_check", False),
    }
    mode = _mode_value(req_type, children)
    if mode is not None:
        values["mode"] = mode
    elif "apply_to_children" in fields:  # older builds
        values["apply_to_children"] = children
    return req_type(**{k: v for k, v in values.items() if k in fields})


def update(parent: Any, did: int, change: Change, own_preset: bool = False, children: bool = False,
           fsrs: bool | None = None, change_others: Change | None = None, own_name: str = "",
           on_done: Callable[[Any], None] | None = None, background: bool = True) -> Any:
    """Apply the change. In the background (with Anki's progress and undo) by default;
    background=False runs it now and returns the result (used at start-up and in tests)."""
    req = build_request(did, change, own_preset, children, fsrs, change_others, own_name)
    if not background:
        out = _mw().col.decks.update_deck_configs(req)
        if on_done:
            on_done(out)
        return out
    from aqt.operations.deck import update_deck_configs

    op = update_deck_configs(parent=parent, input=req)
    if on_done:
        op = op.success(on_done)
    op.run_in_background()
    return None


def fsrs_on() -> bool:
    try:
        return bool(_mw().col.get_config("fsrs", False))
    except Exception:
        return False


def set_list(field: Any, values: list) -> None:
    """Replace the items of a repeated protobuf field."""
    del field[:]
    field.extend(values)
