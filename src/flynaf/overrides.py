import dataclasses

from flynaf import config

BOOLEAN_WORDS = {'true': True, '1': True, 'false': False, '0': False}


def _converted(text: str, current):
    if isinstance(current, bool):
        if text.lower() not in BOOLEAN_WORDS:
            raise ValueError(f'expected true or false, got {text!r}')
        return BOOLEAN_WORDS[text.lower()]
    if isinstance(current, int):
        return int(text)
    if isinstance(current, float):
        return float(text)
    raise ValueError(f'only numbers and switches can be set from the command line, not {type(current).__name__}')


def parsed(assignment: str) -> tuple:
    target, separator, text = assignment.partition('=')
    section, dot, field = target.partition('.')
    if not separator or not dot or not field:
        raise ValueError(f'expected SECTION.field=value, got {assignment!r}')
    group = getattr(config, section, None)
    if not dataclasses.is_dataclass(group) or isinstance(group, type):
        raise ValueError(f'config has no settings called {section!r}')
    if field not in {item.name for item in dataclasses.fields(group)}:
        raise ValueError(f'{section} has no field called {field!r}')
    return section, field, _converted(text, getattr(group, field))


def apply(assignments: list) -> dict:
    changed = {}
    for section, field, value in (parsed(assignment) for assignment in assignments):
        setattr(config, section, dataclasses.replace(getattr(config, section), **{field: value}))
        changed[f'{section}.{field}'] = value
    return changed
