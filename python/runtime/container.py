# The runtime of the kibo-template-viper 2.1.5 Python templates (MIT), copied into every
# generated package. Do not edit by hand.

from __future__ import annotations

import collections.abc
import typing

import dsviper

from .proxy import _NATIVE, Proxy, _adopt, _named, unwrap, wrap

E = typing.TypeVar("E")
K = typing.TypeVar("K")
V = typing.TypeVar("V", bound=dsviper.Value, covariant=True)
_W = typing.TypeVar("_W", bound="View[typing.Any]")
_Vec = typing.TypeVar("_Vec", bound="Vector[typing.Any]")
_Set = typing.TypeVar("_Set", bound="SetView[typing.Any]")
_D = typing.TypeVar("_D", bound="Declared")


class View(typing.Generic[V]):
    """A live view over the Viper container it wraps, which `unwrap_value()` returns.

    An element read is the one the container holds, and an element written is kept,
    not copied - except a set element and a map key, which are copies: changing one
    read from the container does not change it.

    An element given as a native goes through the runtime's conversion: content that does not
    fit (300 for a uint8, a structure of another type) raises dsviper.ViperError, naming the
    element at fault. A Viper value of another type, given where this container is
    expected, raises TypeError.
    """
    __slots__ = ("_value",)

    _value: typing.Any

    def __init__(self, value: typing.Any) -> None:
        self._value = value

    def unwrap_value(self) -> V:
        """The Viper value this container wraps, not a copy."""
        return typing.cast(V, self._value)

    def _unwrap(self) -> typing.Any:
        return self._value

    def type(self) -> dsviper.Type:
        return typing.cast("dsviper.Type", self._value.type())

    def copy(self: _W) -> _W:
        return _adopt(type(self), self._value.copy())

    def __eq__(self, other: object) -> bool:
        other_value = other.unwrap_value() if isinstance(other, View) else other
        if not isinstance(other_value, dsviper.Value) and not isinstance(
                other_value, (list, tuple, set, dict)):
            return NotImplemented
        try:
            return bool(self._value == other_value)
        except (TypeError, ValueError, dsviper.ViperError):
            return False

    def __hash__(self) -> int:
        return typing.cast("int", self._value.hash())

    def __lt__(self, other: View[dsviper.Value]) -> bool:
        return bool(self._value < unwrap(other))

    def __le__(self, other: View[dsviper.Value]) -> bool:
        return bool(self._value <= unwrap(other))

    def __gt__(self, other: View[dsviper.Value]) -> bool:
        return bool(self._value > unwrap(other))

    def __ge__(self, other: View[dsviper.Value]) -> bool:
        return bool(self._value >= unwrap(other))

    def __repr__(self) -> str:
        return repr(self._value)


class Sequence(View[V], typing.Generic[V, E]):
    __slots__ = ()

    def __len__(self) -> int:
        return len(self._value)

    def __iter__(self) -> typing.Iterator[E]:
        return (wrap(element) for element in self._value)

    def __getitem__(self, index: int) -> E:
        return typing.cast("E", wrap(self._value[index]))

    def __contains__(self, element: object) -> bool:
        return _holds(self._value, element)

    def at(self, index: int) -> E:
        return typing.cast("E", wrap(self._value.at(index)))

    def contains(self, element: E) -> bool:
        return _holds(self._value, element)

    def empty(self) -> bool:
        return len(self._value) == 0

    def size(self) -> int:
        return len(self._value)

    def to_list(self) -> list[E]:
        return list(self)

    def to_tuple(self) -> tuple[E, ...]:
        return tuple(self)


class Vector(Sequence[dsviper.ValueVector, E]):
    """A vector. v[i] past the end raises IndexError; remove(e) of an element it does not
    hold raises dsviper.ViperError."""
    __slots__ = ()

    def __setitem__(self, index: int, element: E) -> None:
        self._value[index] = unwrap(element)

    def __delitem__(self, index: int) -> None:
        del self._value[index]

    def set(self, index: int, element: E) -> None:
        self._value.set(index, unwrap(element))

    def append(self, element: E) -> None:
        self._value.append(unwrap(element))

    def insert(self, index: int, element: E) -> None:
        self._value.insert(index, unwrap(element))

    def extend(self, elements: typing.Iterable[E]) -> None:
        for element in elements:
            self._value.append(unwrap(element))

    def pop(self, index: int = -1) -> E:
        return typing.cast("E", wrap(self._value.pop(index)))

    def remove(self, element: E) -> None:
        self._value.remove(unwrap(element))

    def clear(self) -> None:
        self._value.clear()

    def count(self, element: E) -> int:
        return typing.cast("int", self._value.count(unwrap(element)))

    def index(self, element: E) -> int:
        return typing.cast("int", self._value.index(unwrap(element)))

    def exchange(self, first: int, second: int) -> None:
        self._value.exchange(first, second)

    def front(self) -> E:
        return typing.cast("E", wrap(self._value.front()))

    def back(self) -> E:
        return typing.cast("E", wrap(self._value.back()))

    def __add__(self: _Vec, other: Vector[E] | typing.Iterable[E]) -> _Vec:
        return type(self)(self._value + _unwrap_deep(other))

    def __iadd__(self: _Vec, other: Vector[E] | typing.Iterable[E]) -> _Vec:
        self._value += _unwrap_deep(other)
        return self


class SetView(Sequence[dsviper.ValueSet, E]):
    """A set, in sorted order. remove(e) raises KeyError when the set does not hold e;
    discard(e) does not."""
    __slots__ = ()

    def add(self, element: E) -> None:
        self._value.add(unwrap(element))

    def remove(self, element: E) -> None:
        self._value.remove(unwrap(element))

    def discard(self, element: E) -> None:
        self._value.discard(unwrap(element))

    def pop(self) -> E:
        return typing.cast("E", wrap(self._value.pop()))

    def pop_max(self) -> E:
        return typing.cast("E", wrap(self._value.pop_max()))

    def clear(self) -> None:
        self._value.clear()

    def min(self) -> E:
        return typing.cast("E", wrap(self._value.min()))

    def max(self) -> E:
        return typing.cast("E", wrap(self._value.max()))

    def extend(self, elements: typing.Iterable[E]) -> None:
        for element in elements:
            self._value.add(unwrap(element))

    def union(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return type(self)(self._value.union(_unwrap_deep(other)))

    def intersection(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return type(self)(self._value.intersection(_unwrap_deep(other)))

    def difference(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return type(self)(self._value.difference(_unwrap_deep(other)))

    def symmetric_difference(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return type(self)(self._value.symmetric_difference(_unwrap_deep(other)))

    def update(self, other: SetView[E] | typing.Iterable[E]) -> None:
        self._value.update(_unwrap_deep(other))

    def intersection_update(self, other: SetView[E] | typing.Iterable[E]) -> None:
        self._value.intersection_update(_unwrap_deep(other))

    def difference_update(self, other: SetView[E] | typing.Iterable[E]) -> None:
        self._value.difference_update(_unwrap_deep(other))

    def symmetric_difference_update(self, other: SetView[E] | typing.Iterable[E]) -> None:
        self._value.symmetric_difference_update(_unwrap_deep(other))

    def issubset(self, other: SetView[E] | typing.Iterable[E]) -> bool:
        return typing.cast("bool", self._value.issubset(_unwrap_deep(other)))

    def issuperset(self, other: SetView[E] | typing.Iterable[E]) -> bool:
        return typing.cast("bool", self._value.issuperset(_unwrap_deep(other)))

    def isdisjoint(self, other: SetView[E] | typing.Iterable[E]) -> bool:
        return typing.cast("bool", self._value.isdisjoint(_unwrap_deep(other)))

    def __or__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return self.union(other)

    def __and__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return self.intersection(other)

    def __sub__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return self.difference(other)

    def __xor__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        return self.symmetric_difference(other)

    def __ior__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        self.update(other)
        return self

    def __iand__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        self.intersection_update(other)
        return self

    def __isub__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        self.difference_update(other)
        return self

    def __ixor__(self: _Set, other: SetView[E] | typing.Iterable[E]) -> _Set:
        self.symmetric_difference_update(other)
        return self


class Fixed(Sequence[V, E]):
    __slots__ = ()

    def __setitem__(self, index: int, element: E) -> None:
        self._value.set(index, unwrap(element))

    def set(self, index: int, element: E) -> None:
        self._value.set(index, unwrap(element))


class Matrix(View[dsviper.ValueMat], typing.Generic[E]):
    """A mat<T, columns, rows>, column-major: built from and iterated as a list of columns,
    an element at m[column, row], a column by column(index)."""
    __slots__ = ()

    def __len__(self) -> int:
        return len(self._value)

    def __iter__(self) -> typing.Iterator[tuple[E, ...]]:
        return (self.column(index) for index in range(self.columns()))

    @typing.overload
    def __getitem__(self, position: int) -> tuple[E, ...]: ...

    @typing.overload
    def __getitem__(self, position: tuple[int, int]) -> E: ...

    def __getitem__(self, position: int | tuple[int, int]) -> typing.Any:
        if isinstance(position, tuple):
            return wrap(self._value.at(*position))
        return self.column(position)

    @typing.overload
    def __setitem__(self, position: int, element: typing.Sequence[E]) -> None: ...

    @typing.overload
    def __setitem__(self, position: tuple[int, int], element: E) -> None: ...

    def __setitem__(self, position: int | tuple[int, int], element: typing.Any) -> None:
        if isinstance(position, tuple):
            self._value.set(position[0], position[1], unwrap(element))
            return
        for row, held in enumerate(element):
            self._value.set(position, row, unwrap(held))

    def columns(self) -> int:
        return typing.cast("int", self._value.columns())

    def rows(self) -> int:
        return typing.cast("int", self._value.rows())

    def at(self, column: int, row: int) -> E:
        return typing.cast("E", wrap(self._value.at(column, row)))

    def set(self, column: int, row: int, element: E) -> None:
        self._value.set(column, row, unwrap(element))

    def column(self, index: int) -> tuple[E, ...]:
        return tuple(wrap(self._value.at(index, row)) for row in range(self.rows()))

    def size(self) -> int:
        """The number of elements, columns times rows, as the runtime counts them; len() is the
        number of columns, as iteration and m[column] go."""
        return typing.cast("int", self._value.size())

    def to_tuple(self) -> tuple[tuple[E, ...], ...]:
        return tuple(self)


class Mapping(View[dsviper.ValueMap], typing.Generic[K, E]):
    """A map. `m[key]` raises KeyError for a key it does not hold; `get(key)` answers None.

    `keys()`, `values()` and `items()` return lists taken now: a list does not follow the map,
    which can change while one is iterated. A value in it is the map's own, as an element read
    is; a key is a copy."""
    __slots__ = ()

    def __len__(self) -> int:
        return len(self._value)

    def __iter__(self) -> typing.Iterator[K]:
        return (wrap(key) for key in self._value)

    def __getitem__(self, key: K) -> E:
        return typing.cast("E", wrap(self._value.at(unwrap(key))))

    def __setitem__(self, key: K, element: E) -> None:
        self._value.set(unwrap(key), unwrap(element))

    def __delitem__(self, key: K) -> None:
        del self._value[unwrap(key)]

    def __contains__(self, key: object) -> bool:
        return _holds(self._value, key)

    def at(self, key: K) -> E:
        return typing.cast("E", wrap(self._value.at(unwrap(key))))

    def set(self, key: K, element: E) -> None:
        self._value.set(unwrap(key), unwrap(element))

    def get(self, key: K, default: E | None = None) -> E | None:
        return wrap(self._value.get(unwrap(key), unwrap(default))) if default is not None \
            else (wrap(self._value.at(unwrap(key))) if unwrap(key) in self._value else None)

    def setdefault(self, key: K, element: E) -> E:
        return typing.cast("E", wrap(self._value.setdefault(unwrap(key), unwrap(element))))

    def pop(self, key: K, *args: typing.Any) -> E:
        return typing.cast("E", wrap(self._value.pop(unwrap(key), *[unwrap(a) for a in args])))

    def remove(self, key: K) -> None:
        self._value.remove(unwrap(key))

    def discard(self, key: K) -> None:
        self._value.discard(unwrap(key))

    def contains(self, key: K) -> bool:
        return _holds(self._value, key)

    def update(self, other: Mapping[K, E] | dict[K, E]) -> None:
        self._value.update(_unwrap_deep(other))

    def clear(self) -> None:
        self._value.clear()

    def empty(self) -> bool:
        return typing.cast("bool", self._value.empty())

    def size(self) -> int:
        return len(self._value)

    def popitem(self) -> tuple[K, E]:
        key, element = self._value.popitem()
        return wrap(key), wrap(element)

    def min(self) -> K:
        return typing.cast("K", wrap(self._value.min()))

    def max(self) -> K:
        return typing.cast("K", wrap(self._value.max()))

    def keys(self) -> list[K]:
        return list(self)

    def values(self) -> list[E]:
        return [self[key] for key in self]

    def items(self) -> list[tuple[K, E]]:
        return [(key, self[key]) for key in self]


class Ordered(View[dsviper.ValueXArray], typing.Generic[E]):
    """An xarray. x[position] is None for a removed position; a position the array never
    created raises KeyError from x[position] and dsviper.ViperError from at(position), an
    index out of range IndexError."""
    __slots__ = ()

    END = dsviper.ValueXArray.END

    @staticmethod
    def end() -> dsviper.ValueUUId:
        return dsviper.ValueXArray.END

    def __len__(self) -> int:
        return len(self._value)

    def __iter__(self) -> typing.Iterator[E]:
        return (wrap(element) for element in self._value)

    def __getitem__(self, key: int | dsviper.ValueUUId) -> E | None:
        return typing.cast("E | None", wrap(self._value[key]))

    def __setitem__(self, key: int | dsviper.ValueUUId, element: E) -> None:
        self._value[key] = unwrap(element)

    def __delitem__(self, key: int | dsviper.ValueUUId) -> None:
        del self._value[key]

    def __contains__(self, element: object) -> bool:
        return _holds(self._value, element)

    @staticmethod
    def create_position() -> dsviper.ValueUUId:
        return dsviper.ValueXArray.create_position()

    def positions(self) -> list[dsviper.ValueUUId]:
        return typing.cast("list[dsviper.ValueUUId]", self._value.positions())

    def position(self, index: int) -> dsviper.ValueUUId | None:
        return typing.cast("dsviper.ValueUUId | None", self._value.position(index))

    def index(self, position: dsviper.ValueUUId) -> int | None:
        return typing.cast("int | None", self._value.index(position))

    def position_of(self, element: E) -> dsviper.ValueUUId | None:
        for position in self.positions():
            if self.at(position) == element:
                return position
        return None

    def has_position(self, position: dsviper.ValueUUId) -> bool:
        return typing.cast("bool", self._value.has_position(position))

    def at(self, position: dsviper.ValueUUId) -> E | None:
        element = self._value.at(position)
        return None if element is None else wrap(element)

    def set(self, position: dsviper.ValueUUId, element: E) -> None:
        self._value.set(position, unwrap(element))

    def insert(self, before_position: dsviper.ValueUUId, element: E,
               new_position: dsviper.ValueUUId | None = None) -> dsviper.ValueUUId:
        return typing.cast("dsviper.ValueUUId", self._value.insert(before_position, unwrap(element), new_position) if new_position is not None else self._value.insert(before_position, unwrap(element)))

    def insert_position(self, before_position: dsviper.ValueUUId, new_position: dsviper.ValueUUId) -> None:
        self._value.insert_position(before_position, new_position)

    def append(self, element: E) -> dsviper.ValueUUId:
        return typing.cast("dsviper.ValueUUId", self._value.append(unwrap(element)))

    def remove(self, position: dsviper.ValueUUId) -> None:
        self._value.remove(position)

    def items(self) -> list[tuple[dsviper.ValueUUId, E]]:
        return [(position, wrap(element)) for position, element in self._value.items()]

    def disable_position(self, position: dsviper.ValueUUId) -> None:
        self._value.disable_position(position)

    def extend(self, elements: typing.Iterable[E]) -> None:
        for element in elements:
            self._value.append(unwrap(element))

    def contains(self, element: E) -> bool:
        return _holds(self._value, element)

    def to_vector(self) -> Vector[E]:
        return typing.cast("Vector[E]", wrap(self._value.to_vector()))

    def empty(self) -> bool:
        return len(self._value) == 0

    def size(self) -> int:
        return len(self._value)


class Option(View[dsviper.ValueOptional], typing.Generic[E]):
    """An optional: a box holding a value or nothing, not `typing.Optional`. `unwrap()` opens it,
    and raises dsviper.ViperError when it is nil; `get(default)` answers default. `clear()`
    empties it; read from a field, it empties that field."""
    __slots__ = ()

    def __bool__(self) -> bool:
        return not self.is_nil()

    def is_nil(self) -> bool:
        return typing.cast("bool", self._value.is_nil())

    def unwrap(self) -> E:
        return typing.cast("E", wrap(self._value.unwrap()))

    def wrap(self, element: E) -> None:
        self._value.wrap(unwrap(element))

    def get(self, default: E | None = None) -> E:
        """The wrapped element, or default when nil; a nil optional with no default raises,
        as the runtime's get does."""
        return default if self.is_nil() and default is not None else self.unwrap()

    def clear(self) -> None:
        self._value.clear()


class Variant(View[dsviper.ValueVariant], typing.Generic[E]):
    """A variant. Reading an alternative it does not hold (`get_x()`) raises ValueError;
    `is_x()` asks first."""
    __slots__ = ()

    def unwrap(self) -> E:
        return typing.cast("E", wrap(self._value.unwrap()))

    def wrap(self, element: E, type: dsviper.Type | None = None) -> None:
        self._value.wrap(unwrap(element), type) if type is not None \
            else self._value.wrap(unwrap(element))

    def _holds(self, alternative: dsviper.Type) -> bool:
        return typing.cast("bool", self._value.unwrap(encoded=False).type() == alternative)

    def _get(self, alternative: dsviper.Type) -> typing.Any:
        if not self._holds(alternative):
            held = self._value.unwrap(encoded=False).type()
            raise ValueError(f"the variant holds a {held.representation()}, "
                             f"not a {alternative.representation()}")
        return wrap(self._value.unwrap())

    def _set(self, alternative: dsviper.Type, element: typing.Any) -> None:
        self._value.wrap(unwrap(element), alternative)


class AnyValue(View[dsviper.ValueAny]):
    """An any. `clear()` empties it; read from a field, it empties that field."""
    __slots__ = ()

    def __init__(self, value: typing.Any = None) -> None:
        super().__init__(value if isinstance(value, dsviper.ValueAny) else dsviper.ValueAny(_unwrap_deep(value)))

    @classmethod
    def wrap_value(cls, value: dsviper.Value) -> AnyValue:
        """The any over a Viper value, without copying it: a change made through one shows in
        the other. The constructor boxes a ValueAny the same way; copy it explicitly
        (`AnyValue(value.copy())`)."""
        if not isinstance(value, dsviper.ValueAny):
            raise TypeError("this value is not an any")
        return _adopt(cls, value)

    def __bool__(self) -> bool:
        return not self._value.is_nil()

    def is_nil(self) -> bool:
        return typing.cast("bool", self._value.is_nil())

    def unwrap(self) -> typing.Any:
        """What the runtime's any holds, as the runtime gives it (a native for a primitive, a
        runtime Value otherwise), as the C++ Viper::Any does; build a generated class from it
        with its wrap_value."""
        return self._value.unwrap()

    def wrap(self, element: typing.Any) -> None:
        self._value.wrap(unwrap(element))

    def clear(self) -> None:
        self._value.clear()


_CASTS: dict[type, typing.Callable[[typing.Any], typing.Any]] = {
    Vector: dsviper.ValueVector.cast,
    SetView: dsviper.ValueSet.cast,
    Fixed: lambda value: value,
    Matrix: dsviper.ValueMat.cast,
    Mapping: dsviper.ValueMap.cast,
    Ordered: dsviper.ValueXArray.cast,
    Option: dsviper.ValueOptional.cast,
    Variant: dsviper.ValueVariant.cast,
}

_DECLARED: dict[str, type] = {}


def _holds(container: typing.Any, element: object) -> bool:
    return _unwrap_deep(element) in container


def _init_structure(proxy: Proxy[dsviper.ValueStructure], type_: dsviper.TypeStructure,
                    source: dsviper.Value | dict[str, typing.Any] | None, name: str) -> None:
    if type(source) is dict:
        given = _GIVEN.get(type(proxy))
        if given is None:
            given = _GIVEN[type(proxy)] = _as_given(type_)
        built = None
        if given:
            try:
                built = dsviper.ValueStructure(type_, source)
            except (dsviper.ViperError, TypeError):
                pass
        source = built if built is not None else dsviper.ValueStructure(type_, _unwrap_deep(source))
    elif source is None:
        source = dsviper.ValueStructure(type_)
    elif isinstance(source, dict):
        source = _create(type_, source, lambda value: dsviper.ValueStructure(type_, value))
    elif isinstance(source, Proxy):
        raise TypeError(f"{source!r} is a generated value, not a source: copy() it, or pass a dict or a Viper value")
    elif not isinstance(source, dsviper.ValueStructure) or source.type() != type_:
        raise TypeError(f"this value is not a {name}")
    Proxy.__init__(proxy, source)


_REREAD: frozenset[type] = _NATIVE | {list, tuple, dict, set, frozenset}

_AS_GIVEN: dict[typing.Any, bool] = {}

# The verdict of _as_given on a generated class's type, found by the class: cheaper than by the
# type's runtime id, which a constructor would compute at each call.
_GIVEN: dict[type, bool] = {}


def _as_given(type_: typing.Any) -> bool:
    """Whether dsviper can be given a native value of this type as it is. Not when the type holds
    a variant or an xarray: dsviper would read a generated object found in the value through
    its Python protocol, as a sequence, and build another value from it - a variant of another
    alternative, an xarray with new positions. (An any refuses a generated object: the value is
    then unwrapped and given again.) Nor when it holds a set below its
    top: dsviper reads a set from any iterable, so a generator held there would be read by an
    attempt dsviper then refuses, and given again empty."""
    key = type_.runtime_id()
    known = _AS_GIVEN.get(key)
    if known is None:
        known = _AS_GIVEN[key] = _read_as_given(type_, top=True)
    return known


def _read_as_given(type_: typing.Any, top: bool = False) -> bool:
    code = type_.type_code()
    if code in ("variant", "xarray") or (code == "set" and not top):
        return False
    if code == "struct":
        return all(_read_as_given(field.type()) for field in type_.fields())
    if code == "tuple":
        return all(_read_as_given(element) for element in type_.types())
    if code == "map":
        return _read_as_given(type_.key_type()) and _read_as_given(type_.element_type())
    if hasattr(type_, "element_type"):
        return _read_as_given(type_.element_type())
    return True


def _create(type_: typing.Any, value: typing.Any, build: typing.Callable[[typing.Any], typing.Any]) -> typing.Any:
    """The Viper value built from a native one. Where the type allows it, dsviper is given the
    value as it is, at its own speed; refused - it holds a generated object, or is wrong - the
    value is unwrapped and given again, which builds it or raises the error it raised before.
    Only a value that can be read twice is given as it is: a generator, read by the refused
    attempt, would be given again empty."""
    if type(value) in _REREAD and _as_given(type_):
        try:
            return build(value)
        except (dsviper.ViperError, TypeError):
            pass
    return build(_unwrap_deep(value))


def _unwrap_deep(value: typing.Any) -> typing.Any:
    kind = type(value)
    if kind in _NATIVE:
        return value
    if kind is list or kind is tuple:
        if _NATIVE.issuperset(map(type, value)):
            return value
    elif kind is dict:
        if _NATIVE.issuperset(map(type, value)) and _NATIVE.issuperset(map(type, value.values())):
            return value
    if hasattr(value, "_unwrap"):
        return value._unwrap()
    if isinstance(value, collections.abc.Mapping):
        return {_unwrap_deep(k): _unwrap_deep(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return tuple(_unwrap_deep(element) for element in value)
    if isinstance(value, (str, bytes, bytearray, memoryview, dsviper.Value)):
        return value
    if isinstance(value, collections.abc.Iterable):
        return [_unwrap_deep(element) for element in value]
    return value


class Declared:
    __slots__ = ()

    @classmethod
    def type(cls) -> typing.Any:
        raise NotImplementedError

    @classmethod
    def wrap_value(cls: typing.Type[_D], value: dsviper.Value) -> _D:
        """The container over a Viper value, which must be of exactly this type, without copying
        it: a change made through one shows in the other. The constructor boxes a value of
        this type the same way; copy it explicitly (`Cls(value.copy())`)."""
        if not isinstance(value, dsviper.Value) or value.type() != cls.type():
            raise TypeError(f"this value is not a {cls.type().representation()}")
        return _adopt(cls, value)

    def __init__(self, value: typing.Any = None) -> None:
        expected = type(self).type()
        if hasattr(value, "_unwrap"):
            value = value._unwrap()
        elif not isinstance(value, dsviper.Value):
            view = next(base for base in type(self).__mro__ if base in _CASTS)
            built = _create(expected, value, lambda given: _CASTS[view](dsviper.Value.create(expected, given)))
            View.__init__(typing.cast(View[typing.Any], self), built)
            return
        if isinstance(value, dsviper.Value) and value.type() == expected:
            View.__init__(typing.cast(View[typing.Any], self), value)
            return
        view = next(base for base in type(self).__mro__ if base in _CASTS)
        if isinstance(value, dsviper.Value):
            try:                                # an element of an optional, an alternative of a variant
                built = _CASTS[view](dsviper.Value.create(expected, value))
            except dsviper.ViperError as refusal:
                raise TypeError(f"this value is not a {expected.representation()}") from refusal
        else:
            built = _CASTS[view](dsviper.Value.create(expected, value))
        View.__init__(typing.cast(View[typing.Any], self), built)


def declare(*classes: typing.Any) -> None:
    for cls in classes:
        _DECLARED[cls.type().representation()] = cls
        _specialize(cls)


# The codes of the values wrap() boxes; a value of another type is handed back as Viper gives it.
_BOXED: frozenset[str] = frozenset({"struct", "enum", "key", "any", "map", "xarray", "optional",
                                    "variant", "vector", "set", "vec", "tuple", "mat"})


def _reader(type_: typing.Any) -> typing.Callable[[typing.Any], typing.Any] | None:
    """How a value of this type read from a container is handed back, decided once from the
    type rather than at each read: as Viper gives it (None), in its structure's class, or by
    wrap(). A structure's class is found at the first read, its unit being imported by then."""
    code = type_.type_code()
    if code not in _BOXED:
        return None
    if code != "struct":
        return wrap
    found: list[typing.Any] = []

    def structure(value: typing.Any) -> typing.Any:
        if not found:
            found.append(_named(type_))
        return _adopt(found[0], value)
    return structure


def _specialize(cls: typing.Any) -> None:
    """Read the elements of a declared vector, set, vec or map the way their type decides."""
    type_ = cls.type()
    code = type_.type_code()
    if code in ("vector", "set", "vec"):
        read = _reader(type_.element_type())
        if read is None:
            cls.__iter__ = lambda self: iter(self._value)
            cls.__getitem__ = lambda self, index: self._value[index]
        else:
            cls.__iter__ = lambda self: map(read, self._value)
            cls.__getitem__ = lambda self, index: read(self._value[index])
    elif code == "map":
        read_key, read = _reader(type_.key_type()), _reader(type_.element_type())
        if read_key is None:
            cls.__iter__ = lambda self: iter(self._value)
        else:
            cls.__iter__ = lambda self: map(read_key, self._value)
        if read is None:
            cls.__getitem__ = lambda self, key: self._value.at(unwrap(key))
        else:
            cls.__getitem__ = lambda self, key: read(self._value.at(unwrap(key)))


def declared(value: typing.Any) -> typing.Any:
    return _DECLARED.get(value.type().representation())
