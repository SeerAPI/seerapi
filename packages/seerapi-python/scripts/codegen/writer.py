"""缩进感知的 Python 源码构建器（CodeWriter）。

本模块只关注“如何以清晰、不易出错的方式拼装 Python 源码文本”，
不依赖任何 OpenAPI 或 SpecIR 概念。

配合生成流水线末尾的 ``ruff check --fix`` 与 ``ruff format``，
调用方无需手动计算空格前缀、长行折行或 import 排序，只需用上下文管理器
表达代码的缩进层次即可。

典型用法::

    w = CodeWriter()
    with w.block('class PetClient(_BaseResourceClient):', trailing_blank=2):
        w.docstring('精灵接口。')
        w.blank()
        with w.block('async def get(self, id: int) -> B.Pet:'):
            w.docstring('获取单个精灵。', args=[('id', '精灵 ID')])
            with w.parens('return await self._transport.request_model(', ')'):
                w.line("'GET',")
                w.line("f'/v2/pet/{id}',")
    source = w.build()

上述调用将生成::

    class PetClient(_BaseResourceClient):
        \"\"\"精灵接口。\"\"\"

        async def get(self, id: int) -> B.Pet:
            \"\"\"获取单个精灵。

            Args:
                id: 精灵 ID
            \"\"\"
            return await self._transport.request_model(
                'GET',
                f'/v2/pet/{id}',
            )
"""

from collections.abc import Generator, Sequence
from contextlib import contextmanager
import textwrap


def escape_docstring(text: str) -> str:
    """转义 docstring 中的反斜杠与三引号，并去除首尾空白。

    例如将包含三双引号或反斜杠的原始文案安全转义，避免提前闭合生成的 docstring。
    """
    return text.replace('\\', '\\\\').replace('"""', '\\"\\"\\"').strip()


class CodeWriter:
    """缩进感知的 Python 源码拼接器。

    所有写入方法都以当前缩进层级（``_level * _indent_unit``）为基准：
    - 空白行不附加前导空格，避免产生尾随空白。
    - 静态多行代码片段可通过 :meth:`raw` 自动反缩进后按当前层级嵌入。
    - 复合语句与多行括号调用分别通过 :meth:`block` 与 :meth:`parens` 托管缩进，
      使生成器源码的视觉层次与产出代码的缩进层次保持 1:1 对齐。
    """

    def __init__(self, indent_unit: str = '    ') -> None:
        self._indent_unit = indent_unit
        self._level = 0
        self._lines: list[str] = []

    @property
    def _prefix(self) -> str:
        return self._indent_unit * self._level

    def line(self, text: str = '') -> None:
        """写入单行代码；传入空字符串时写入真正空行（不带缩进空格）。"""
        if not text:
            self._lines.append('')
        else:
            self._lines.append(f'{self._prefix}{text}')

    def blank(self, count: int = 1) -> None:
        """连续写入 ``count`` 个空行。"""
        for _ in range(count):
            self._lines.append('')

    def raw(self, text: str) -> None:
        """嵌入一段固定多行 Python 代码片段。

        会自动对 ``text`` 执行 ``textwrap.dedent`` 并剥除首尾多余换行，
        再逐行按当前缩进层级写入（片段内部的空行保持为空白）。

        示例::

            with w.block('class Foo:'):
                w.raw('''
                    x: int = 1

                    def bar(self) -> int:
                        return self.x
                ''')
        """
        normalized = textwrap.dedent(text).strip('\n')
        for raw_line in normalized.split('\n'):
            self.line(raw_line)

    @contextmanager
    def indent(self) -> Generator[None, None, None]:
        """在上下文内将缩进层级加 1，退出时恢复。"""
        self._level += 1
        try:
            yield
        finally:
            self._level -= 1

    @contextmanager
    def block(
        self, header: str, *, trailing_blank: int = 0
    ) -> Generator[None, None, None]:
        """写入代码块头（如 ``class`` / ``def`` / ``if``）并进入下一级缩进。

        Args:
            header: 块头行，通常以 ``:`` 结尾。
            trailing_blank: 块结束后追加的空行数，便于按 PEP 8 分隔类或方法。
        """
        self.line(header)
        with self.indent():
            yield
        if trailing_blank:
            self.blank(trailing_blank)

    @contextmanager
    def parens(
        self,
        opener: str,
        closer: str,
        *,
        trailing_blank: int = 0,
    ) -> Generator[None, None, None]:
        """写入多行括号/花括号/元组包裹块（如函数调用或字典字面量）。

        示例::

            with w.parens('RESOURCE_REGISTRY: dict[str, ResourceMeta] = {', '}'):
                w.line("'pet': ...,")

        Args:
            opener: 开括号行（如 ``'call('`` 或 ``'DATA = {'``）。
            closer: 闭括号行（如 ``')'``、``'),'`` 或 ``'}'``）。
            trailing_blank: 块结束后追加的空行数。
        """
        self.line(opener)
        with self.indent():
            yield
        self.line(closer)
        if trailing_blank:
            self.blank(trailing_blank)

    def docstring(
        self,
        summary: str,
        description: str = '',
        *,
        args: Sequence[tuple[str, str]] = (),
    ) -> None:
        """按当前缩进写入单行或 Google 风格多行 docstring。

        规则：
        - ``summary``、``description``、``args`` 全部为空时不输出任何内容。
        - 仅有 ``summary``（且无 ``description`` 与 ``args``）时输出单行
          ``\"\"\"summary\"\"\"``。
        - 包含 ``description`` 或 ``args`` 时输出标准多行 Google 风格文档，
          若转义后的 ``description`` 与首行相同则自动去重。
        """
        headline = escape_docstring(summary or description)
        body = escape_docstring(description)
        if not headline and not args:
            return
        if not args and not description:
            self.line(f'"""{headline}"""')
            return

        self.line(f'"""{headline}')
        if body and body != headline:
            self.blank()
            self.line(body)
        if args:
            self.blank()
            self.line('Args:')
            with self.indent():
                for arg_name, arg_desc in args:
                    self.line(f'{arg_name}: {escape_docstring(arg_desc)}')
        self.line('"""')

    def build(self) -> str:
        """汇总所有已写入行并返回以 LF 结尾的源码文本。"""
        return '\n'.join(self._lines) + '\n'
