from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class StatusTarefa(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    PENDENTE: _ClassVar[StatusTarefa]
    EM_ANDAMENTO: _ClassVar[StatusTarefa]
    CONCLUIDA: _ClassVar[StatusTarefa]
PENDENTE: StatusTarefa
EM_ANDAMENTO: StatusTarefa
CONCLUIDA: StatusTarefa

class Tarefa(_message.Message):
    __slots__ = ("id", "titulo", "descricao", "status", "criada_por")
    ID_FIELD_NUMBER: _ClassVar[int]
    TITULO_FIELD_NUMBER: _ClassVar[int]
    DESCRICAO_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CRIADA_POR_FIELD_NUMBER: _ClassVar[int]
    id: int
    titulo: str
    descricao: str
    status: StatusTarefa
    criada_por: str
    def __init__(self, id: _Optional[int] = ..., titulo: _Optional[str] = ..., descricao: _Optional[str] = ..., status: _Optional[_Union[StatusTarefa, str]] = ..., criada_por: _Optional[str] = ...) -> None: ...

class NovaTarefa(_message.Message):
    __slots__ = ("titulo", "descricao")
    TITULO_FIELD_NUMBER: _ClassVar[int]
    DESCRICAO_FIELD_NUMBER: _ClassVar[int]
    titulo: str
    descricao: str
    def __init__(self, titulo: _Optional[str] = ..., descricao: _Optional[str] = ...) -> None: ...

class TarefaId(_message.Message):
    __slots__ = ("id",)
    ID_FIELD_NUMBER: _ClassVar[int]
    id: int
    def __init__(self, id: _Optional[int] = ...) -> None: ...

class FiltroTarefas(_message.Message):
    __slots__ = ("filtrar_por_status", "status")
    FILTRAR_POR_STATUS_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    filtrar_por_status: bool
    status: StatusTarefa
    def __init__(self, filtrar_por_status: _Optional[bool] = ..., status: _Optional[_Union[StatusTarefa, str]] = ...) -> None: ...

class ResumoCriacao(_message.Message):
    __slots__ = ("quantidade", "ids")
    QUANTIDADE_FIELD_NUMBER: _ClassVar[int]
    IDS_FIELD_NUMBER: _ClassVar[int]
    quantidade: int
    ids: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, quantidade: _Optional[int] = ..., ids: _Optional[_Iterable[int]] = ...) -> None: ...

class AtualizacaoStatus(_message.Message):
    __slots__ = ("id", "novo_status")
    ID_FIELD_NUMBER: _ClassVar[int]
    NOVO_STATUS_FIELD_NUMBER: _ClassVar[int]
    id: int
    novo_status: StatusTarefa
    def __init__(self, id: _Optional[int] = ..., novo_status: _Optional[_Union[StatusTarefa, str]] = ...) -> None: ...

class EventoTarefa(_message.Message):
    __slots__ = ("mensagem", "tarefa")
    MENSAGEM_FIELD_NUMBER: _ClassVar[int]
    TAREFA_FIELD_NUMBER: _ClassVar[int]
    mensagem: str
    tarefa: Tarefa
    def __init__(self, mensagem: _Optional[str] = ..., tarefa: _Optional[_Union[Tarefa, _Mapping]] = ...) -> None: ...
