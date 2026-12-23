"""Thin nanobind bindings to CBMC and EBMC."""

from collections.abc import Iterator, Sequence, Set
import enum
from typing import overload


class CProverError(RuntimeError):
    pass

class InvariantFailed(RuntimeError):
    pass

def config_set(args: Sequence[str]) -> None:
    """
    Set CBMC's global `config` from command-line style options, e.g.
    ``config_set(['-D', 'N=3', '--32', '-I', 'include'])``.
    """

def set_message_callback(callback: object | None) -> None:
    """
    Route CBMC messages to ``callback(level, text)``; None prints to sys.stderr.
    """

def set_verbosity(verbosity: int) -> None:
    """
    Message levels: 1 error, 2 warning, 4 result, 6 status, 8 statistics, 9 progress, 10 debug.
    """

def get_verbosity() -> int: ...

ID_empty_string: str = ''

ID_let: str = 'let'

ID_let_binding: str = 'let_binding'

ID_nil: str = 'nil'

ID_type: str = 'type'

ID_bool: str = 'bool'

ID_c_bitint: str = 'c_bitint'

ID_c_bool: str = 'c_bool'

ID_c_signed_bitint: str = 'c_signed_bitint'

ID_c_typeof_unqual: str = 'c_typeof_unqual'

ID_c_unsigned_bitint: str = 'c_unsigned_bitint'

ID_proper_bool: str = 'proper_bool'

ID_signedbv: str = 'signedbv'

ID_unsignedbv: str = 'unsignedbv'

ID_verilog_signedbv: str = 'verilog_signedbv'

ID_verilog_unsignedbv: str = 'verilog_unsignedbv'

ID_floatbv: str = 'floatbv'

ID_fixedbv: str = 'fixedbv'

ID_x86_extended: str = 'x86_extended'

ID_C_source_location: str = '#source_location'

ID_C_end_location: str = '#end_location'

ID_C_is_padding: str = '#is_padding'

ID_C_do_not_dump: str = 'C_do_not_dump'

ID_file: str = 'file'

ID_line: str = 'line'

ID_column: str = 'column'

ID_comment: str = 'comment'

ID_property_class: str = 'property_class'

ID_property_fatal: str = 'property_fatal'

ID_property_id: str = 'property_id'

ID_function: str = 'function'

ID_mathematical_function: str = 'mathematical_function'

ID_code: str = 'code'

ID_typecast: str = 'typecast'

ID_static_cast: str = 'static_cast'

ID_dynamic_cast: str = 'dynamic_cast'

ID_const_cast: str = 'const_cast'

ID_reinterpret_cast: str = 'reinterpret_cast'

ID_index: str = 'index'

ID_ptrmember: str = 'ptrmember'

ID_member: str = 'member'

ID_member_name: str = 'member_name'

ID_C_member_name: str = '#member_name'

ID_equal: str = '='

ID_implies: str = '=>'

ID_and: str = 'and'

ID_nand: str = 'nand'

ID_or: str = 'or'

ID_nor: str = 'nor'

ID_xor: str = 'xor'

ID_xnor: str = 'xnor'

ID_not: str = 'not'

ID_bitand: str = 'bitand'

ID_bitor: str = 'bitor'

ID_bitnot: str = 'bitnot'

ID_bitxor: str = 'bitxor'

ID_bitnand: str = 'bitnand'

ID_bitnor: str = 'bitnor'

ID_bitxnor: str = 'bitxnor'

ID_notequal: str = 'notequal'

ID_if: str = 'if'

ID_symbol: str = 'symbol'

ID_nondet_symbol: str = 'nondet_symbol'

ID_predicate_symbol: str = 'predicate_symbol'

ID_predicate_next_symbol: str = 'predicate_next_symbol'

ID_nondet_bool: str = 'nondet_bool'

ID_empty: str = 'empty'

ID_side_effect: str = 'side_effect'

ID_statement: str = 'statement'

ID_statement_expression: str = 'statement_expression'

ID_value: str = 'value'

ID_constant: str = 'constant'

ID_block: str = 'block'

ID_decl: str = 'decl'

ID_dead: str = 'dead'

ID_assign: str = 'assign'

ID_assign_div: str = 'assign_div'

ID_assign_mult: str = 'assign*'

ID_assign_plus: str = 'assign+'

ID_assign_minus: str = 'assign-'

ID_assign_mod: str = 'assign_mod'

ID_assign_shl: str = 'assign_shl'

ID_assign_shr: str = 'assign_shr'

ID_assign_ashr: str = 'assign_ashr'

ID_assign_lshr: str = 'assign_lshr'

ID_assign_bitand: str = 'assign_bitand'

ID_assign_bitxor: str = 'assign_bitxor'

ID_assign_bitor: str = 'assign_bitor'

ID_assume: str = 'assume'

ID_assert: str = 'assert'

ID_assertion: str = 'assertion'

ID_precondition: str = 'precondition'

ID_postcondition: str = 'postcondition'

ID_precondition_instance: str = 'precondition_instance'

ID_goto: str = 'goto'

ID_gcc_computed_goto: str = 'gcc_computed_goto'

ID_ifthenelse: str = 'ifthenelse'

ID_label: str = 'label'

ID_break: str = 'break'

ID_continue: str = 'continue'

ID_function_call: str = 'function_call'

ID_return: str = 'return'

ID_skip: str = 'skip'

ID_arguments: str = 'arguments'

ID_array: str = 'array'

ID_C_index_type: str = '#index_type'

ID_size: str = 'size'

ID_frontend_pointer: str = 'frontend_pointer'

ID_pointer: str = 'pointer'

ID_block_pointer: str = 'block_pointer'

ID_switch: str = 'switch'

ID_switch_case: str = 'switch_case'

ID_gcc_switch_case_range: str = 'gcc_switch_case_range'

ID_for: str = 'for'

ID_while: str = 'while'

ID_dowhile: str = 'dowhile'

ID_int: str = 'int'

ID_integer: str = 'integer'

ID_natural: str = 'natural'

ID_real: str = 'real'

ID_rational: str = 'rational'

ID_complex: str = 'complex'

ID_signed: str = 'signed'

ID_unsigned: str = 'unsigned'

ID_asm: str = 'asm'

ID_gcc_asm_input: str = 'gcc_asm_input'

ID_gcc_asm_output: str = 'gcc_asm_output'

ID_gcc_asm_clobbered_register: str = 'gcc_asm_clobbered_register'

ID_incomplete: str = 'incomplete'

ID_incomplete_class: str = 'incomplete_class'

ID_C_incomplete: str = '#incomplete'

ID_identifier: str = 'identifier'

ID_name: str = 'name'

ID_inner_name: str = 'inner_name'

ID_cpp_name: str = 'cpp_name'

ID_component_cpp_name: str = 'component_cpp_name'

ID_C_id_class: str = '#id_class'

ID_declaration: str = 'declaration'

ID_declaration_list: str = 'declaration_list'

ID_declarator: str = 'declarator'

ID_struct: str = 'struct'

ID_c_bit_field: str = 'c_bit_field'

ID_union: str = 'union'

ID_class: str = 'class'

ID_merged_type: str = 'merged_type'

ID_range: str = 'range'

ID_from: str = 'from'

ID_to: str = 'to'

ID_module: str = 'module'

ID_parameter: str = 'parameter'

ID_component_name: str = 'component_name'

ID_component_number: str = 'component_number'

ID_tag: str = 'tag'

ID_default: str = 'default'

ID_C_default_value: str = '#default_value'

ID_base_name: str = 'base_name'

ID_C_base_name: str = '#base_name'

ID_string: str = 'string'

ID_regex: str = 'regex'

ID_is_cstring: str = 'is_cstring'

ID_C_string_constant: str = '#string_constant'

ID_string_constant: str = 'string_constant'

ID_cstrlen: str = 'cstrlen'

ID_is_sentinel_dll: str = 'is_sentinel_dll'

ID_width: str = 'width'

ID_components: str = 'components'

ID_bv: str = 'bv'

ID_f: str = 'f'

ID_with: str = 'with'

ID_trans: str = 'trans'

ID_throw: str = 'throw'

ID_try_catch: str = 'try_catch'

ID_noexcept: str = 'noexcept'

ID_CPROVER_throw: str = 'CPROVER_throw'

ID_CPROVER_try_catch: str = 'CPROVER_try_catch'

ID_CPROVER_try_finally: str = 'CPROVER_try_finally'

ID_protection: str = 'protection'

ID_private: str = 'private'

ID_public: str = 'public'

ID_protected: str = 'protected'

ID_virtual: str = 'virtual'

ID_volatile: str = 'volatile'

ID_const: str = 'const'

ID_constexpr: str = 'constexpr'

ID_inline: str = 'inline'

ID_forall: str = 'forall'

ID_exists: str = 'exists'

ID_repeat: str = 'repeat'

ID_extractbit: str = 'extractbit'

ID_extractbits: str = 'extractbits'

ID_update_bit: str = 'update_bit'

ID_update_bits: str = 'update_bits'

ID_zero_extend: str = 'zero_extend'

ID_C_reference: str = '#reference'

ID_C_rvalue_reference: str = '#rvalue_reference'

ID_true: str = 'true'

ID_false: str = 'false'

ID_address_of: str = 'address_of'

ID_object_address: str = 'object_address'

ID_field_address: str = 'field_address'

ID_element_address: str = 'element_address'

ID_dereference: str = 'dereference'

ID_C_lvalue: str = '#lvalue'

ID_C_base: str = '#base'

ID_destination: str = 'destination'

ID_main: str = 'main'

ID_expression: str = 'expression'

ID_allocate: str = 'allocate'

ID_reallocate: str = 'reallocate'

ID_C_cxx_alloc_type: str = '#cxx_alloc_type'

ID_cpp_new: str = 'cpp_new'

ID_cpp_delete: str = 'cpp_delete'

ID_cpp_new_array: str = 'cpp_new[]'

ID_cpp_delete_array: str = 'cpp_delete[]'

ID_java_new: str = 'java_new'

ID_java_new_array: str = 'java_new_array'

ID_java_new_array_data: str = 'java_new_array_data'

ID_java_string_literal: str = 'java_string_literal'

ID_printf: str = 'printf'

ID_input: str = 'input'

ID_output: str = 'output'

ID_nondet: str = 'nondet'

ID_NULL: str = 'NULL'

ID_nullptr: str = 'nullptr'

ID_c_enum: str = 'c_enum'

ID_enum_underlying_type: str = 'enum_underlying_type'

ID_enumeration: str = 'enumeration'

ID_elements: str = 'elements'

ID_unknown: str = 'unknown'

ID_uninitialized: str = 'uninitialized'

ID_invalid: str = 'invalid'

ID_C_invalid_object: str = '#invalid_object'

ID_pointer_offset: str = 'pointer_offset'

ID_pointer_object: str = 'pointer_object'

ID_is_invalid_pointer: str = 'is_invalid_pointer'

ID_ieee_float_equal: str = 'ieee_float_equal'

ID_ieee_float_notequal: str = 'ieee_float_notequal'

ID_isnan: str = 'isnan'

ID_lambda: str = 'lambda'

ID_named_term: str = 'named_term'

ID_array_comprehension: str = 'array_comprehension'

ID_array_of: str = 'array_of'

ID_array_equal: str = 'array_equal'

ID_array_set: str = 'array_set'

ID_array_copy: str = 'array_copy'

ID_array_list: str = 'array_list'

ID_euclidean_mod: str = 'euclidean_mod'

ID_mod: str = 'mod'

ID_shr: str = 'shr'

ID_ashr: str = 'ashr'

ID_lshr: str = 'lshr'

ID_shl: str = 'shl'

ID_rol: str = 'rol'

ID_ror: str = 'ror'

ID_comma: str = 'comma'

ID_concatenation: str = 'concatenation'

ID_infinity: str = 'infinity'

ID_return_type: str = 'return_type'

ID_typedef: str = 'typedef'

ID_typedef_type: str = 'typedef_type'

ID_C_typedef: str = '#typedef'

ID_extern: str = 'extern'

ID_static: str = 'static'

ID_auto: str = 'auto'

ID_register: str = 'register'

ID_thread_local: str = 'thread_local'

ID_thread: str = 'thread'

ID_C_thread_local: str = '#thread_local'

ID_C_static_lifetime: str = '#static_lifetime'

ID_mutable: str = 'mutable'

ID_void: str = 'void'

ID_int8: str = 'int8'

ID_int16: str = 'int16'

ID_int32: str = 'int32'

ID_int64: str = 'int64'

ID_ptr32: str = 'ptr32'

ID_ptr64: str = 'ptr64'

ID_char: str = 'char'

ID_short: str = 'short'

ID_long: str = 'long'

ID_float: str = 'float'

ID_double: str = 'double'

ID_byte: str = 'byte'

ID_boolean: str = 'boolean'

ID_long_double: str = 'long_double'

ID_signed_char: str = 'signed_char'

ID_unsigned_char: str = 'unsigned_char'

ID_signed_int: str = 'signed_int'

ID_unsigned_int: str = 'unsigned_int'

ID_signed_long_int: str = 'signed_long_int'

ID_unsigned_long_int: str = 'unsigned_long_int'

ID_signed_short_int: str = 'signed_short_int'

ID_unsigned_short_int: str = 'unsigned_short_int'

ID_signed_long_long_int: str = 'signed_long_long_int'

ID_unsigned_long_long_int: str = 'unsigned_long_long_int'

ID_signed_int128: str = 'signed_int128'

ID_unsigned_int128: str = 'unsigned_int128'

ID_C_inlined: str = '#inlined'

ID_hide: str = 'hide'

ID_abs: str = 'abs'

ID_sign: str = 'sign'

ID_access: str = 'access'

ID_C_access: str = '#access'

ID_postincrement: str = 'postincrement'

ID_postdecrement: str = 'postdecrement'

ID_preincrement: str = 'preincrement'

ID_predecrement: str = 'predecrement'

ID_integer_bits: str = 'integer_bits'

ID_KnR: str = 'KnR'

ID_C_KnR: str = '#KnR'

ID_constraint_select_one: str = 'constraint_select_one'

ID_cond: str = 'cond'

ID_isfinite: str = 'isfinite'

ID_isinf: str = 'isinf'

ID_isnormal: str = 'isnormal'

ID_alignof: str = 'alignof'

ID_clang_builtin_convertvector: str = 'clang_builtin_convertvector'

ID_gcc_builtin_va_arg: str = 'gcc_builtin_va_arg'

ID_gcc_builtin_types_compatible_p: str = 'gcc_builtin_types_compatible_p'

ID_gcc_builtin_has_attribute: str = 'gcc_builtin_has_attribute'

ID_va_start: str = 'va_start'

ID_gcc_float16: str = 'gcc_float16'

ID_gcc_float32: str = 'gcc_float32'

ID_gcc_float32x: str = 'gcc_float32x'

ID_gcc_float64: str = 'gcc_float64'

ID_gcc_float64x: str = 'gcc_float64x'

ID_gcc_float80: str = 'gcc_float80'

ID_gcc_float128: str = 'gcc_float128'

ID_gcc_float128x: str = 'gcc_float128x'

ID_gcc_int128: str = 'gcc_int128'

ID_gcc_decimal32: str = 'gcc_decimal32'

ID_gcc_decimal64: str = 'gcc_decimal64'

ID_gcc_decimal128: str = 'gcc_decimal128'

ID_builtin_offsetof: str = 'builtin_offsetof'

ID_0: str = '0'

ID_1: str = '1'

ID_sizeof: str = 'sizeof'

ID_type_arg: str = 'type_arg'

ID_expr_arg: str = 'expr_arg'

ID_expression_list: str = 'expression_list'

ID_initializer_list: str = 'initializer_list'

ID_gcc_conditional_expression: str = 'gcc_conditional_expression'

ID_gcc_local_label: str = 'gcc_local_label'

ID_gcc: str = 'gcc'

ID_msc: str = 'msc'

ID_typeof: str = 'typeof'

ID_ellipsis: str = 'ellipsis'

ID_flavor: str = 'flavor'

ID_ge: str = '>='

ID_le: str = '<='

ID_gt: str = '>'

ID_lt: str = '<'

ID_plus: str = '+'

ID_minus: str = '-'

ID_unary_minus: str = 'unary-'

ID_unary_plus: str = 'unary+'

ID_mult: str = '*'

ID_div: str = '/'

ID_power: str = '**'

ID_factorial_power: str = 'factorial_power'

ID_C_pretty_name: str = '#pretty_name'

ID_C_class: str = '#class'

ID_C_field: str = '#field'

ID_C_interface: str = '#interface'

ID_designated_initializer: str = 'designated_initializer'

ID_designator: str = 'designator'

ID_member_designator: str = 'member_designator'

ID_index_designator: str = 'index_designator'

ID_C_constant: str = '#constant'

ID_C_volatile: str = '#volatile'

ID_C_restricted: str = '#restricted'

ID_C_identifier: str = '#identifier'

ID_C_implicit: str = '#implicit'

ID_C_ptr32: str = '#ptr32'

ID_C_ptr64: str = '#ptr64'

ID_C_atomic: str = '#atomic'

ID_restrict: str = 'restrict'

ID_byte_extract_big_endian: str = 'byte_extract_big_endian'

ID_byte_extract_little_endian: str = 'byte_extract_little_endian'

ID_byte_update_big_endian: str = 'byte_update_big_endian'

ID_byte_update_little_endian: str = 'byte_update_little_endian'

ID_replication: str = 'replication'

ID_cprover_atomic: str = 'cprover_atomic'

ID_atomic: str = 'atomic'

ID_atomic_type_specifier: str = 'atomic_type_specifier'

ID_atomic_begin: str = 'atomic_begin'

ID_atomic_end: str = 'atomic_end'

ID_start_thread: str = 'start_thread'

ID_end_thread: str = 'end_thread'

ID_coverage_criterion: str = 'coverage_criterion'

ID_initializer: str = 'initializer'

ID_anonymous: str = 'anonymous'

ID_C_is_anonymous: str = '#is_anonymous'

ID_is_enum_constant: str = 'is_enum_constant'

ID_is_inline: str = 'is_inline'

ID_is_extern: str = 'is_extern'

ID_is_synchronized: str = 'is_synchronized'

ID_is_native_method: str = 'is_native_method'

ID_is_varargs_method: str = 'is_varargs_method'

ID_is_global: str = 'is_global'

ID_is_thread_local: str = 'is_thread_local'

ID_is_parameter: str = 'is_parameter'

ID_is_member: str = 'is_member'

ID_is_type: str = 'is_type'

ID_is_register: str = 'is_register'

ID_is_typedef: str = 'is_typedef'

ID_is_static: str = 'is_static'

ID_is_template: str = 'is_template'

ID_is_static_assert: str = 'is_static_assert'

ID_is_virtual: str = 'is_virtual'

ID_C_is_virtual: str = '#is_virtual'

ID_literal: str = 'literal'

ID_literal_vector: str = 'literal_vector'

ID_literals: str = 'literals'

ID_member_initializers: str = 'member_initializers'

ID_member_initializer: str = 'member_initializer'

ID_method_qualifier: str = 'method_qualifier'

ID_methods: str = 'methods'

ID_static_members: str = 'static_members'

ID_constructor: str = 'constructor'

ID_destructor: str = 'destructor'

ID_bases: str = 'bases'

ID_base: str = 'base'

ID_from_base: str = 'from_base'

ID_operator: str = 'operator'

ID_template: str = 'template'

ID_template_class_instance: str = 'template_class_instance'

ID_template_function_instance: str = 'template_function_instance'

ID_template_type: str = 'template_type'

ID_template_args: str = 'template_args'

ID_template_parameter: str = 'template_parameter'

ID_template_parameter_symbol_type: str = 'template_parameter_symbol_type'

ID_template_parameters: str = 'template_parameters'

ID_C_template: str = '#template'

ID_C_template_arguments: str = '#template_arguments'

ID_C_template_case: str = '#template_case'

ID_typename: str = 'typename'

ID_C: str = 'C'

ID_cpp: str = 'cpp'

ID_java: str = 'java'

ID_decl_block: str = 'decl_block'

ID_decl_type: str = 'decl_type'

ID_parameters: str = 'parameters'

ID_wchar_t: str = 'wchar_t'

ID_char16_t: str = 'char16_t'

ID_char32_t: str = 'char32_t'

ID_size_t: str = 'size_t'

ID_ssize_t: str = 'ssize_t'

ID_mode: str = 'mode'

ID_this: str = 'this'

ID_C_this: str = '#this'

ID_reduction_and: str = 'reduction_and'

ID_reduction_or: str = 'reduction_or'

ID_reduction_nand: str = 'reduction_nand'

ID_reduction_nor: str = 'reduction_nor'

ID_reduction_xor: str = 'reduction_xor'

ID_reduction_xnor: str = 'reduction_xnor'

ID_body: str = 'body'

ID_temporary_object: str = 'temporary_object'

ID_overflow_plus: str = 'overflow-+'

ID_overflow_minus: str = 'overflow--'

ID_overflow_mult: str = 'overflow-*'

ID_overflow_unary_minus: str = 'overflow-unary-'

ID_object_descriptor: str = 'object_descriptor'

ID_is_dynamic_object: str = 'is_dynamic_object'

ID_dynamic_object: str = 'dynamic_object'

ID_C_dynamic: str = '#dynamic'

ID_pointer_in_range: str = 'pointer_in_range'

ID_object_size: str = 'object_size'

ID_separate: str = 'separate'

ID_live_object: str = 'live_object'

ID_writeable_object: str = 'writeable_object'

ID_integer_address: str = 'integer_address'

ID_integer_address_object: str = 'integer_address_object'

ID_null_object: str = 'NULL-object'

ID_static_object: str = 'static_object'

ID_stack_object: str = 'stack_object'

ID_C_is_failed_symbol: str = '#is_failed_symbol'

ID_C_failed_symbol: str = '#failed_symbol'

ID_friend: str = 'friend'

ID_C_friends: str = '#friends'

ID_explicit: str = 'explicit'

ID_storage_spec: str = 'storage_spec'

ID_member_spec: str = 'member_spec'

ID_msc_declspec: str = 'msc_declspec'

ID_packed: str = 'packed'

ID_C_packed: str = '#packed'

ID_transparent_union: str = 'transparent_union'

ID_C_transparent_union: str = '#transparent_union'

ID_aligned: str = 'aligned'

ID_C_alignment: str = '#alignment'

ID_frontend_vector: str = 'frontend_vector'

ID_vector: str = 'vector'

ID_abstract: str = 'abstract'

ID_function_application: str = 'function_application'

ID_cpp_declarator: str = 'cpp_declarator'

ID_cpp_linkage_spec: str = 'cpp_linkage_spec'

ID_cpp_namespace_spec: str = 'cpp_namespace_spec'

ID_cpp_storage_spec: str = 'cpp_storage_spec'

ID_cpp_using: str = 'cpp_using'

ID_cpp_declaration: str = 'cpp_declaration'

ID_cpp_static_assert: str = 'cpp_static_assert'

ID_cpp_member_spec: str = 'cpp_member_spec'

ID_C_c_type: str = '#c_type'

ID_C_c_bitint_width: str = '#c_bitint_width'

ID_namespace: str = 'namespace'

ID_linkage: str = 'linkage'

ID_decltype: str = 'decltype'

ID_C_tag_only_declaration: str = '#tag_only_declaration'

ID_struct_tag: str = 'struct_tag'

ID_union_tag: str = 'union_tag'

ID_c_enum_tag: str = 'c_enum_tag'

ID_verilog_case_equality: str = 'verilog_case_equality'

ID_verilog_case_inequality: str = 'verilog_case_inequality'

ID_user_specified_predicate: str = 'user_specified_predicate'

ID_user_specified_parameter_predicates: str = 'user_specified_parameter_predicates'

ID_user_specified_return_predicates: str = 'user_specified_return_predicates'

ID_unassigned: str = 'unassigned'

ID_new_object: str = 'new_object'

ID_complex_real: str = 'complex_real'

ID_complex_imag: str = 'complex_imag'

ID_imag: str = 'imag'

ID_msc_try_except: str = 'msc_try_except'

ID_msc_try_finally: str = 'msc_try_finally'

ID_msc_leave: str = 'msc_leave'

ID_msc_uuidof: str = 'msc_uuidof'

ID_msc_if_exists: str = 'msc_if_exists'

ID_msc_if_not_exists: str = 'msc_if_not_exists'

ID_msc_underlying_type: str = 'msc_underlying_type'

ID_msc_based: str = 'msc_based'

ID_alias: str = 'alias'

ID_ptr_object: str = 'ptr_object'

ID_C_c_sizeof_type: str = '#c_sizeof_type'

ID_array_update: str = 'array_update'

ID_update: str = 'update'

ID_static_assert: str = 'static_assert'

ID_gcc_attribute_mode: str = 'gcc_attribute_mode'

ID_built_in: str = '<built-in>'

ID_exception_list: str = 'exception_list'

ID_exception_id: str = 'exception_id'

ID_predicate_passive_symbol: str = 'predicate_passive_symbol'

ID_cw_va_arg_typeof: str = 'cw_va_arg_typeof'

ID_fence: str = 'fence'

ID_sync: str = 'sync'

ID_lwsync: str = 'lwsync'

ID_isync: str = 'isync'

ID_WRfence: str = 'WRfence'

ID_RRfence: str = 'RRfence'

ID_RWfence: str = 'RWfence'

ID_WWfence: str = 'WWfence'

ID_RRcumul: str = 'RRcumul'

ID_RWcumul: str = 'RWcumul'

ID_WWcumul: str = 'WWcumul'

ID_WRcumul: str = 'WRcumul'

ID_generic_selection: str = 'generic_selection'

ID_generic_associations: str = 'generic_associations'

ID_generic_association: str = 'generic_association'

ID_floatbv_plus: str = 'floatbv_plus'

ID_floatbv_minus: str = 'floatbv_minus'

ID_floatbv_mult: str = 'floatbv_mult'

ID_floatbv_div: str = 'floatbv_div'

ID_floatbv_mod: str = 'floatbv_mod'

ID_floatbv_rem: str = 'floatbv_rem'

ID_floatbv_fma: str = 'floatbv_fma'

ID_floatbv_typecast: str = 'floatbv_typecast'

ID_floatbv_round_to_integral: str = 'floatbv_round_to_integral'

ID_compound_literal: str = 'compound_literal'

ID_custom_bv: str = 'custom_bv'

ID_custom_unsignedbv: str = 'custom_unsignedbv'

ID_custom_signedbv: str = 'custom_signedbv'

ID_custom_fixedbv: str = 'custom_fixedbv'

ID_custom_floatbv: str = 'custom_floatbv'

ID_C_SSA_symbol: str = '#SSA_symbol'

ID_L0: str = 'L0'

ID_L1: str = 'L1'

ID_L2: str = 'L2'

ID_L1_object_identifier: str = 'L1_object_identifier'

ID_already_typechecked: str = 'already_typechecked'

ID_C_va_arg_type: str = '#va_arg_type'

ID_smt2_symbol: str = 'smt2_symbol'

ID_onehot: str = 'onehot'

ID_onehot0: str = 'onehot0'

ID_popcount: str = 'popcount'

ID_function_type: str = 'function_type'

ID_nodiscard: str = 'nodiscard'

ID_C_nodiscard: str = '#nodiscard'

ID_noreturn: str = 'noreturn'

ID_C_noreturn: str = '#noreturn'

ID_weak: str = 'weak'

ID_is_weak: str = 'is_weak'

ID_used: str = 'used'

ID_is_used: str = 'is_used'

ID_C_spec_loop_invariant: str = '#spec_loop_invariant'

ID_C_spec_decreases: str = '#spec_decreases'

ID_C_spec_requires: str = '#spec_requires'

ID_C_spec_ensures: str = '#spec_ensures'

ID_C_spec_assigns: str = '#spec_assigns'

ID_C_spec_frees: str = '#spec_frees'

ID_target_list: str = 'target_list'

ID_conditional_target_group: str = 'conditional_target_group'

ID_virtual_function: str = 'virtual_function'

ID_element_type: str = 'element_type'

ID_working_directory: str = 'working_directory'

ID_section: str = 'section'

ID_bswap: str = 'bswap'

ID_java_bytecode_index: str = 'java_bytecode_index'

ID_java_instanceof: str = 'java_instanceof'

ID_java_super_method_call: str = 'java_super_method_call'

ID_java_enum_static_unwind: str = 'java_enum_static_unwind'

ID_push_catch: str = 'push_catch'

ID_pop_catch: str = 'pop_catch'

ID_exception_landingpad: str = 'exception_landingpad'

ID_length_upper_bound: str = 'length_upper_bound'

ID_cprover_associate_array_to_pointer_func: str = 'cprover_associate_array_to_pointer_func'

ID_cprover_associate_length_to_array_func: str = 'cprover_associate_length_to_array_func'

ID_cprover_char_literal_func: str = 'cprover_char_literal_func'

ID_cprover_string_literal_func: str = 'cprover_string_literal_func'

ID_cprover_string_char_at_func: str = 'cprover_string_char_at_func'

ID_cprover_string_char_set_func: str = 'cprover_string_char_set_func'

ID_cprover_string_code_point_at_func: str = 'cprover_string_code_point_at_func'

ID_cprover_string_code_point_before_func: str = 'cprover_string_code_point_before_func'

ID_cprover_string_code_point_count_func: str = 'cprover_string_code_point_count_func'

ID_cprover_string_offset_by_code_point_func: str = 'cprover_string_offset_by_code_point_func'

ID_cprover_string_compare_to_func: str = 'cprover_string_compare_to_func'

ID_cprover_string_concat_func: str = 'cprover_string_concat_func'

ID_cprover_string_concat_char_func: str = 'cprover_string_concat_char_func'

ID_cprover_string_concat_code_point_func: str = 'cprover_string_concat_code_point_func'

ID_cprover_string_constrain_characters_func: str = 'cprover_string_constrain_characters_func'

ID_cprover_string_contains_func: str = 'cprover_string_contains_func'

ID_cprover_string_copy_func: str = 'cprover_string_copy_func'

ID_cprover_string_delete_func: str = 'cprover_string_delete_func'

ID_cprover_string_delete_char_at_func: str = 'cprover_string_delete_char_at_func'

ID_cprover_string_equal_func: str = 'cprover_string_equal_func'

ID_cprover_string_equals_ignore_case_func: str = 'cprover_string_equals_ignore_case_func'

ID_cprover_string_empty_string_func: str = 'cprover_string_empty_string_func'

ID_cprover_string_endswith_func: str = 'cprover_string_endswith_func'

ID_cprover_string_format_func: str = 'cprover_string_format_func'

ID_cprover_string_index_of_func: str = 'cprover_string_index_of_func'

ID_cprover_string_insert_func: str = 'cprover_string_insert_func'

ID_cprover_string_is_prefix_func: str = 'cprover_string_is_prefix_func'

ID_cprover_string_is_suffix_func: str = 'cprover_string_is_suffix_func'

ID_cprover_string_is_empty_func: str = 'cprover_string_is_empty_func'

ID_cprover_string_last_index_of_func: str = 'cprover_string_last_index_of_func'

ID_cprover_string_length_func: str = 'cprover_string_length_func'

ID_cprover_string_of_int_func: str = 'cprover_string_of_int_func'

ID_cprover_string_of_int_hex_func: str = 'cprover_string_of_int_hex_func'

ID_cprover_string_of_long_func: str = 'cprover_string_of_long_func'

ID_cprover_string_of_float_func: str = 'cprover_string_of_float_func'

ID_cprover_string_of_float_scientific_notation_func: str = ...

ID_cprover_string_of_double_func: str = 'cprover_string_of_double_func'

ID_cprover_string_parse_int_func: str = 'cprover_string_parse_int_func'

ID_cprover_string_is_valid_int_func: str = 'cprover_string_is_valid_int_func'

ID_cprover_string_is_valid_long_func: str = 'cprover_string_is_valid_long_func'

ID_cprover_string_replace_func: str = 'cprover_string_replace_func'

ID_cprover_string_set_length_func: str = 'cprover_string_set_length_func'

ID_cprover_string_startswith_func: str = 'cprover_string_startswith_func'

ID_cprover_string_substring_func: str = 'cprover_string_substring_func'

ID_cprover_string_to_lower_case_func: str = 'cprover_string_to_lower_case_func'

ID_cprover_string_to_upper_case_func: str = 'cprover_string_to_upper_case_func'

ID_cprover_string_trim_func: str = 'cprover_string_trim_func'

ID_cprover_string_to_regex_func: str = 'cprover_string_to_regex_func'

ID_cprover_string_in_regex_func: str = 'cprover_string_in_regex_func'

ID_cprover_regex_range_func: str = 'cprover_regex_range_func'

ID_cprover_regex_concat_func: str = 'cprover_regex_concat_func'

ID_cprover_regex_star_func: str = 'cprover_regex_star_func'

ID_cprover_regex_plus_func: str = 'cprover_regex_plus_func'

ID_cprover_regex_opt_func: str = 'cprover_regex_opt_func'

ID_cprover_regex_loop_func: str = 'cprover_regex_loop_func'

ID_cprover_regex_union_func: str = 'cprover_regex_union_func'

ID_cprover_regex_inter_func: str = 'cprover_regex_inter_func'

ID_cprover_regex_comp_func: str = 'cprover_regex_comp_func'

ID_cprover_regex_diff_func: str = 'cprover_regex_diff_func'

ID_cprover_regex_all_func: str = 'cprover_regex_all_func'

ID_cprover_regex_allchar_func: str = 'cprover_regex_allchar_func'

ID_cprover_regex_none_func: str = 'cprover_regex_none_func'

ID_skip_initialize: str = 'skip_initialize'

ID_basic_block_source_lines: str = 'basic_block_source_lines'

ID_is_nondet_nullable: str = 'is_nondet_nullable'

ID_array_replace: str = 'array_replace'

ID_switch_case_number: str = 'switch_case_number'

ID_java_array_access: str = 'java_array_access'

ID_java_member_access: str = 'java_member_access'

ID_C_java_generic_parameter: str = '#java_generic_parameter'

ID_C_java_generics_class_type: str = '#java_generics_class_type'

ID_C_java_implicitly_generic_class_type: str = '#java_implicitly_generic_class_type'

ID_C_java_generic_symbol: str = '#java_generic_symbol'

ID_generic_types: str = 'generic_types'

ID_implicit_generic_types: str = '#implicit_generic_types'

ID_type_variables: str = 'type_variables'

ID_handle_type: str = 'handle_type'

ID_java_lambda_method_handle: str = 'java_lambda_method_handle'

ID_java_lambda_method_handle_index: str = 'lambda_method_handle_index'

ID_java_lambda_method_handles: str = 'lambda_method_handles'

ID_havoc_object: str = 'havoc_object'

ID_overflow_shl: str = 'overflow-shl'

ID_C_no_initialization_required: str = '#no_initialization_required'

ID_C_no_nondet_initialization: str = '#no_nondet_initialization'

ID_overlay_class: str = 'java::org.cprover.OverlayClassImplementation'

ID_overlay_method: str = 'java::org.cprover.OverlayMethodImplementation'

ID_ignored_method: str = 'java::org.cprover.IgnoredMethodImplementation'

ID_is_annotation: str = 'is_annotation'

ID_C_annotations: str = '#annotations'

ID_final: str = 'final'

ID_bits_per_byte: str = 'bits_per_byte'

ID_C_abstract: str = '#abstract'

ID_synthetic: str = 'synthetic'

ID_interface: str = 'interface'

ID_C_must_not_throw: str = '#must_not_throw'

ID_is_inner_class: str = 'is_inner_class'

ID_is_anonymous: str = 'is_anonymous'

ID_outer_class: str = 'outer_class'

ID_is_bridge_method: str = 'is_bridge_method'

ID_C_is_operator: str = '#is_operator'

ID_C_not_accessible: str = '#not_accessible'

ID_C_override_constantness: str = '#override_constantness'

ID_C_bound: str = '#bound'

ID_C_is_static: str = '#is_static'

ID_C_call_by_value: str = '#call_by_value'

ID_C_virtual_name: str = '#virtual_name'

ID_C_unnamed_object: str = '#unnamed_object'

ID_C_temporary_avoided: str = '#temporary_avoided'

ID_C_qualifier: str = '#qualifier'

ID_C_array_ini: str = '#array_ini'

ID_r_ok: str = 'r_ok'

ID_w_ok: str = 'w_ok'

ID_rw_ok: str = 'rw_ok'

ID_old: str = 'old'

ID_loop_entry: str = 'loop_entry'

ID_super_class: str = 'super_class'

ID_exceptions_thrown_list: str = 'exceptions_thrown_list'

ID_C_java_method_type: str = '#java_method_type'

ID_compiled: str = 'compiled'

ID_partial_specialization_args: str = 'partial_specialization_args'

ID_specialization_of: str = 'specialization_of'

ID_init_args: str = 'init_args'

ID_ambiguous: str = 'ambiguous'

ID_specialization_template_args: str = 'specialization_template_args'

ID_full_template_args: str = 'full_template_args'

ID_instantiated_with: str = 'instantiated_with'

ID_template_methods: str = 'template_methods'

ID_cpp_not_typechecked: str = 'cpp_not_typechecked'

ID_noaccess: str = 'noaccess'

ID_is_operator: str = 'is_operator'

ID_is_cast_operator: str = 'is_cast_operator'

ID_is_explicit: str = 'is_explicit'

ID_is_mutable: str = 'is_mutable'

ID_virtual_name: str = 'virtual_name'

ID_is_pure_virtual: str = 'is_pure_virtual'

ID_is_vtptr: str = 'is_vtptr'

ID_prefix: str = 'prefix'

ID_cv: str = 'cv'

ID_cpp_dummy_destructor: str = 'cpp_dummy_destructor'

ID_cast_expression: str = 'cast_expression'

ID_pod_constructor: str = 'pod_constructor'

ID_template_decls: str = 'template_decls'

ID_throw_decl: str = 'throw_decl'

ID_typeid: str = 'typeid'

ID_C_quoted: str = '#quoted'

ID_to_member: str = 'to_member'

ID_pointer_to_member: str = 'pointer_to_member'

ID_tuple: str = 'tuple'

ID_function_body: str = 'function_body'

ID_get_may: str = 'get_may'

ID_set_may: str = 'set_may'

ID_clear_may: str = 'clear_may'

ID_get_must: str = 'get_must'

ID_set_must: str = 'set_must'

ID_clear_must: str = 'clear_must'

ID_pragma: str = 'pragma'

ID___atomic_add_fetch: str = '__atomic_add_fetch'

ID___atomic_and_fetch: str = '__atomic_and_fetch'

ID___atomic_compare_exchange: str = '__atomic_compare_exchange'

ID___atomic_compare_exchange_n: str = '__atomic_compare_exchange_n'

ID___atomic_exchange: str = '__atomic_exchange'

ID___atomic_exchange_n: str = '__atomic_exchange_n'

ID___atomic_fetch_add: str = '__atomic_fetch_add'

ID___atomic_fetch_and: str = '__atomic_fetch_and'

ID___atomic_fetch_nand: str = '__atomic_fetch_nand'

ID___atomic_fetch_or: str = '__atomic_fetch_or'

ID___atomic_fetch_sub: str = '__atomic_fetch_sub'

ID___atomic_fetch_xor: str = '__atomic_fetch_xor'

ID___atomic_load: str = '__atomic_load'

ID___atomic_load_n: str = '__atomic_load_n'

ID___atomic_nand_fetch: str = '__atomic_nand_fetch'

ID___atomic_or_fetch: str = '__atomic_or_fetch'

ID___atomic_store: str = '__atomic_store'

ID___atomic_store_n: str = '__atomic_store_n'

ID___atomic_sub_fetch: str = '__atomic_sub_fetch'

ID___atomic_xor_fetch: str = '__atomic_xor_fetch'

ID___sync_add_and_fetch: str = '__sync_add_and_fetch'

ID___sync_and_and_fetch: str = '__sync_and_and_fetch'

ID___sync_bool_compare_and_swap: str = '__sync_bool_compare_and_swap'

ID___sync_fetch_and_add: str = '__sync_fetch_and_add'

ID___sync_fetch_and_and: str = '__sync_fetch_and_and'

ID___sync_fetch_and_nand: str = '__sync_fetch_and_nand'

ID___sync_fetch_and_or: str = '__sync_fetch_and_or'

ID___sync_fetch_and_sub: str = '__sync_fetch_and_sub'

ID___sync_fetch_and_xor: str = '__sync_fetch_and_xor'

ID___sync_lock_release: str = '__sync_lock_release'

ID___sync_lock_test_and_set: str = '__sync_lock_test_and_set'

ID___sync_nand_and_fetch: str = '__sync_nand_and_fetch'

ID___sync_or_and_fetch: str = '__sync_or_and_fetch'

ID___sync_sub_and_fetch: str = '__sync_sub_and_fetch'

ID___sync_val_compare_and_swap: str = '__sync_val_compare_and_swap'

ID___sync_xor_and_fetch: str = '__sync_xor_and_fetch'

ID_statement_list: str = 'Statement List'

ID_statement_list_type: str = 'statement_list_type'

ID_statement_list_function: str = 'statement_list_function'

ID_statement_list_function_block: str = 'statement_list_function_block'

ID_statement_list_main_function: str = 'Main'

ID_statement_list_data_block: str = 'statement_list_data_block'

ID_statement_list_version: str = 'statement_list_version'

ID_statement_list_var_input: str = 'statement_list_var_input'

ID_statement_list_var_inout: str = 'statement_list_var_inout'

ID_statement_list_var_output: str = 'statement_list_var_output'

ID_statement_list_var_constant: str = 'statement_list_var_constant'

ID_statement_list_var_temp: str = 'statement_list_var_temp'

ID_statement_list_var_static: str = 'statement_list_var_static'

ID_statement_list_return: str = 'statement_list_return'

ID_statement_list_return_value_id: str = 'Ret_Val'

ID_statement_list_var_entry: str = 'statement_list_var_entry'

ID_statement_list_var_decls: str = 'statement_list_var_decls'

ID_statement_list_network: str = 'statement_list_network'

ID_statement_list_networks: str = 'statement_list_networks'

ID_statement_list_title: str = 'statement_list_title'

ID_statement_list_identifier: str = 'statement_list_identifier'

ID_statement_list_load: str = 'statement_list_load'

ID_statement_list_transfer: str = 'statement_list_transfer'

ID_statement_list_call: str = 'statement_list_call'

ID_statement_list_nop: str = 'statement_list_nop'

ID_statement_list_const_add: str = 'statement_list_const_add'

ID_statement_list_accu_int_add: str = 'statement_list_accu_int_add'

ID_statement_list_accu_int_sub: str = 'statement_list_accu_int_sub'

ID_statement_list_accu_int_mul: str = 'statement_list_accu_int_mul'

ID_statement_list_accu_int_div: str = 'statement_list_accu_int_div'

ID_statement_list_accu_int_eq: str = 'statement_list_accu_int_eq'

ID_statement_list_accu_int_neq: str = 'statement_list_accu_int_neq'

ID_statement_list_accu_int_gt: str = 'statement_list_accu_int_gt'

ID_statement_list_accu_int_lt: str = 'statement_list_accu_int_lt'

ID_statement_list_accu_int_gte: str = 'statement_list_accu_int_gte'

ID_statement_list_accu_int_lte: str = 'statement_list_accu_int_lte'

ID_statement_list_accu_real_add: str = 'statement_list_accu_real_add'

ID_statement_list_accu_real_sub: str = 'statement_list_accu_real_sub'

ID_statement_list_accu_real_mul: str = 'statement_list_accu_real_mul'

ID_statement_list_accu_real_div: str = 'statement_list_accu_real_div'

ID_statement_list_accu_real_eq: str = 'statement_list_accu_real_eq'

ID_statement_list_accu_real_neq: str = 'statement_list_accu_real_neq'

ID_statement_list_accu_real_gt: str = 'statement_list_accu_real_gt'

ID_statement_list_accu_real_lt: str = 'statement_list_accu_real_lt'

ID_statement_list_accu_real_gte: str = 'statement_list_accu_real_gte'

ID_statement_list_accu_real_lte: str = 'statement_list_accu_real_lte'

ID_statement_list_accu_dint_add: str = 'statement_list_accu_dint_add'

ID_statement_list_accu_dint_sub: str = 'statement_list_accu_dint_sub'

ID_statement_list_accu_dint_mul: str = 'statement_list_accu_dint_mul'

ID_statement_list_accu_dint_div: str = 'statement_list_accu_dint_div'

ID_statement_list_accu_dint_eq: str = 'statement_list_accu_dint_eq'

ID_statement_list_accu_dint_neq: str = 'statement_list_accu_dint_neq'

ID_statement_list_accu_dint_gt: str = 'statement_list_accu_dint_gt'

ID_statement_list_accu_dint_lt: str = 'statement_list_accu_dint_lt'

ID_statement_list_accu_dint_gte: str = 'statement_list_accu_dint_gte'

ID_statement_list_accu_dint_lte: str = 'statement_list_accu_dint_lte'

ID_statement_list_and: str = 'statement_list_and'

ID_statement_list_and_not: str = 'statement_list_and_not'

ID_statement_list_or: str = 'statement_list_or'

ID_statement_list_or_not: str = 'statement_list_or_not'

ID_statement_list_xor: str = 'statement_list_xor'

ID_statement_list_xor_not: str = 'statement_list_xor_not'

ID_statement_list_and_nested: str = 'statement_list_and_nested'

ID_statement_list_and_not_nested: str = 'statement_list_and_not_nested'

ID_statement_list_or_nested: str = 'statement_list_or_nested'

ID_statement_list_or_not_nested: str = 'statement_list_or_not_nested'

ID_statement_list_xor_nested: str = 'statement_list_xor_nested'

ID_statement_list_xor_not_nested: str = 'statement_list_xor_not_nested'

ID_statement_list_nesting_closed: str = 'statement_list_nesting_closed'

ID_statement_list_assign: str = 'statement_list_assign'

ID_statement_list_set_rlo: str = 'statement_list_set_rlo'

ID_statement_list_clr_rlo: str = 'statement_list_clr_rlo'

ID_statement_list_set: str = 'statement_list_set'

ID_statement_list_reset: str = 'statement_list_reset'

ID_statement_list_not: str = 'statement_list_not'

ID_statement_list_jump_unconditional: str = 'statement_list_jump_unconditional'

ID_statement_list_jump_conditional: str = 'statement_list_jump_conditional'

ID_statement_list_jump_conditional_not: str = 'statement_list_jump_conditional_not'

ID_statement_list_instruction: str = 'statement_list_instruction'

ID_statement_list_instructions: str = 'statement_list_instructions'

ID_max_value: str = 'max_value'

ID_min_value: str = 'min_value'

ID_constant_interval: str = 'constant_interval'

ID_C_bounds_check: str = '#bounds_check'

ID_count_leading_zeros: str = 'count_leading_zeros'

ID_vector_equal: str = 'vector-='

ID_vector_notequal: str = 'vector-!='

ID_vector_ge: str = 'vector->='

ID_vector_le: str = 'vector-<='

ID_vector_gt: str = 'vector->'

ID_vector_lt: str = 'vector-<'

ID_shuffle_vector: str = 'shuffle_vector'

ID_count_trailing_zeros: str = 'count_trailing_zeros'

ID_find_first_set: str = 'find_first_set'

ID_empty_union: str = 'empty_union'

ID_bitreverse: str = 'bitreverse'

ID_saturating_minus: str = 'saturating_minus'

ID_saturating_plus: str = 'saturating_plus'

ID_annotated_pointer_constant: str = 'annotated_pointer_constant'

ID_C_flexible_array_member: str = '#flexible_array_member'

ID_state: str = 'state'

ID_initial_state: str = 'initial_state'

ID_evaluate: str = 'evaluate'

ID_allocate_state: str = 'allocate_state'

ID_reallocate_state: str = 'reallocate_state'

ID_deallocate_state: str = 'deallocate_state'

ID_update_state: str = 'update_state'

ID_enter_scope_state: str = 'enter_scope_state'

ID_exit_scope_state: str = 'exit_scope_state'

ID_state_r_ok: str = 'state_r_ok'

ID_state_w_ok: str = 'state_w_ok'

ID_state_rw_ok: str = 'state_rw_ok'

ID_state_type_compatible: str = 'state_type_compatible'

ID_state_cstrlen: str = 'state_cstrlen'

ID_state_is_cstring: str = 'state_is_cstring'

ID_state_is_dynamic_object: str = 'state_is_dynamic_object'

ID_state_is_sentinel_dll: str = 'state_is_sentinel_dll'

ID_state_live_object: str = 'state_live_object'

ID_state_writeable_object: str = 'state_writeable_object'

ID_state_object_size: str = 'state_object_size'

ID_overflow_result_plus: str = 'overflow_result-+'

ID_overflow_result_minus: str = 'overflow_result--'

ID_overflow_result_mult: str = 'overflow_result-*'

ID_overflow_result_shl: str = 'overflow_result-shl'

ID_overflow_result_unary_minus: str = 'overflow_result-unary-'

ID_field_sensitive_ssa: str = 'field_sensitive_ssa'

ID_checked_assigns: str = 'checked_assigns'

ID_enum_is_in_range: str = 'enum_is_in_range'

ID_prophecy_rw_ok: str = 'prophecy_rw_ok'

ID_prophecy_r_ok: str = 'prophecy_r_ok'

ID_prophecy_w_ok: str = 'prophecy_w_ok'

ID_prophecy_pointer_in_range: str = 'prophecy_pointer_in_range'

ID_bit_cast: str = 'bit_cast'

ID_AG: str = 'AG'

ID_AF: str = 'AF'

ID_AX: str = 'AX'

ID_AU: str = 'AU'

ID_AR: str = 'AR'

ID_EG: str = 'EG'

ID_EF: str = 'EF'

ID_EX: str = 'EX'

ID_EU: str = 'EU'

ID_ER: str = 'ER'

ID_U: str = 'U'

ID_weak_U: str = 'weak_U'

ID_R: str = 'R'

ID_strong_R: str = 'strong_R'

ID_A: str = 'A'

ID_F: str = 'F'

ID_E: str = 'E'

ID_G: str = 'G'

ID_X: str = 'X'

ID_case: str = 'case'

ID_scope: str = 'scope'

ID_smv_abs: str = 'smv_abs'

ID_smv_array: str = 'smv_array'

ID_smv_bitimplies: str = 'smv_bitimplies'

ID_smv_bit_selection: str = 'smv_bit_selection'

ID_smv_bool: str = 'smv_bool'

ID_smv_cases: str = 'smv_cases'

ID_smv_count: str = 'smv_count'

ID_smv_enumeration: str = 'smv_enumeration'

ID_smv_extend: str = 'smv_extend'

ID_smv_identifier: str = 'smv_identifier'

ID_smv_iff: str = 'smv_iff'

ID_smv_max: str = 'smv_max'

ID_smv_min: str = 'smv_min'

ID_smv_module_instance: str = 'smv_module_instance'

ID_smv_next: str = 'smv_next'

ID_C_smv_iff: str = '"#smv_iff"'

ID_smv_range: str = 'smv_range'

ID_smv_resize: str = 'smv_resize'

ID_smv_toint: str = 'smv_toint'

ID_smv_self: str = 'smv_self'

ID_smv_set: str = 'smv_set'

ID_smv_setin: str = 'smv_setin'

ID_smv_setnotin: str = 'smv_setnotin'

ID_smv_signed_cast: str = 'smv_signed_cast'

ID_smv_signed_word: str = 'smv_signed_word'

ID_smv_sizeof: str = 'smv_sizeof'

ID_smv_process_module_instance: str = 'smv_process_module_instance'

ID_smv_swconst: str = 'smv_swconst'

ID_smv_union: str = 'smv_union'

ID_smv_unsigned_cast: str = 'smv_unsigned_cast'

ID_smv_unsigned_word: str = 'smv_unsigned_word'

ID_smv_uwconst: str = 'smv_uwconst'

ID_smv_word: str = 'smv_word'

ID_smv_word1: str = 'smv_word1'

ID_smv_word_constant: str = 'smv_word_constant'

ID_smv_H: str = 'smv_H'

ID_smv_bounded_H: str = 'smv_bounded_H'

ID_smv_O: str = 'smv_O'

ID_smv_bounded_O: str = 'smv_bounded_O'

ID_smv_S: str = 'smv_S'

ID_smv_T: str = 'smv_T'

ID_smv_Y: str = 'smv_Y'

ID_smv_Z: str = 'smv_Z'

ID_smv_EBF: str = 'smv_EBF'

ID_smv_ABF: str = 'smv_ABF'

ID_smv_EBG: str = 'smv_EBG'

ID_smv_ABG: str = 'smv_ABG'

ID_smv_ABU: str = 'smv_ABU'

ID_smv_EBU: str = 'smv_EBU'

ID_sva_boolean: str = 'sva_boolean'

ID_sva_accept_on: str = 'sva_accept_on'

ID_sva_reject_on: str = 'sva_reject_on'

ID_sva_sync_accept_on: str = 'sva_sync_accept_on'

ID_sva_sync_reject_on: str = 'sva_sync_reject_on'

ID_sva_implicit_strong: str = 'sva_implicit_strong'

ID_sva_implicit_weak: str = 'sva_implicit_weak'

ID_sva_strong: str = 'sva_strong'

ID_sva_weak: str = 'sva_weak'

ID_sva_if: str = 'sva_if'

ID_sva_case: str = 'sva_case'

ID_sva_cycle_delay: str = 'sva_cycle_delay'

ID_sva_cycle_delay_star: str = 'sva_cycle_delay_star'

ID_sva_cycle_delay_plus: str = 'sva_cycle_delay_plus'

ID_sva_disable_iff: str = 'sva_disable_iff'

ID_sva_sequence_disable_iff: str = 'sva_sequence_disable_iff'

ID_sva_sequence_first_match: str = 'sva_sequence_first_match'

ID_sva_sequence_goto_repetition: str = 'sva_sequence_goto_repetition'

ID_sva_sequence_intersect: str = 'sva_sequence_intersect'

ID_sva_sequence_non_consecutive_repetition: str = 'sva_sequence_non_consecutive_repetition'

ID_sva_sequence_property: str = 'sva_sequence_property'

ID_sva_sequence_property_instance: str = 'sva_sequence_property_instance'

ID_sva_sequence_repetition_star: str = 'sva_sequence_repetition_star'

ID_sva_sequence_repetition_plus: str = 'sva_sequence_repetition_plus'

ID_sva_sequence_throughout: str = 'sva_sequence_throughout'

ID_sva_sequence_within: str = 'sva_sequence_within'

ID_sva_always: str = 'sva_always'

ID_sva_ranged_always: str = 'sva_ranged_always'

ID_sva_s_always: str = 'sva_s_always'

ID_sva_assume: str = 'sva_assume'

ID_sva_cover: str = 'sva_cover'

ID_sva_nexttime: str = 'sva_nexttime'

ID_sva_indexed_nexttime: str = 'sva_indexed_nexttime'

ID_sva_s_nexttime: str = 'sva_s_nexttime'

ID_sva_indexed_s_nexttime: str = 'sva_indexed_s_nexttime'

ID_sva_eventually: str = 'sva_eventually'

ID_sva_s_eventually: str = 'sva_s_eventually'

ID_sva_ranged_s_eventually: str = 'sva_ranged_s_eventually'

ID_sva_until: str = 'sva_until'

ID_sva_s_until: str = 'sva_s_until'

ID_sva_until_with: str = 'sva_until_with'

ID_sva_s_until_with: str = 'sva_s_until_with'

ID_sva_overlapped_followed_by: str = 'sva_overlapped_followed_by'

ID_sva_nonoverlapped_followed_by: str = 'sva_nonoverlapped_followed_by'

ID_sva_overlapped_implication: str = 'sva_overlapped_implication'

ID_sva_non_overlapped_implication: str = 'sva_non_overlapped_implication'

ID_sva_and: str = 'sva_and'

ID_sva_iff: str = 'sva_iff'

ID_sva_implies: str = 'sva_implies'

ID_sva_not: str = 'sva_not'

ID_sva_or: str = 'sva_or'

ID_C_const: str = '#const'

ID_C_offset: str = '#offset'

ID_C_increasing: str = '#increasing'

ID_direction: str = 'direction'

ID_ports: str = 'ports'

ID_preresolved: str = 'preresolved'

ID_inst: str = 'inst'

ID_Verilog: str = 'Verilog'

ID_verilog_action_else: str = 'verilog_action_else'

ID_verilog_action_then: str = 'verilog_action_then'

ID_verilog_action_then_else: str = 'verilog_action_then_else'

ID_verilog_array_range: str = 'verilog_array_range'

ID_verilog_assignment_pattern: str = 'verilog_assignment_pattern'

ID_verilog_assignment_pattern_default: str = 'verilog_assignment_pattern_default'

ID_verilog_assignment_pattern_index: str = 'verilog_assignment_pattern_index'

ID_verilog_assignment_pattern_with_type: str = 'verilog_assignment_pattern_with_type'

ID_verilog_assignment_pattern_replication: str = 'verilog_assignment_pattern_replication'

ID_verilog_associative_array: str = 'verilog_associative_array'

ID_verilog_case: str = 'verilog_case'

ID_verilog_casez: str = 'verilog_casez'

ID_verilog_casex: str = 'verilog_casex'

ID_verilog_declarations: str = 'verilog_declarations'

ID_verilog_default_clocking: str = 'verilog_default_clocking'

ID_verilog_default_disable: str = 'verilog_default_disable'

ID_verilog_identifier: str = 'verilog_identifier'

ID_verilog_instance_array: str = 'verilog_instance_array'

ID_verilog_interconnect: str = 'verilog_interconnect'

ID_verilog_lifetime: str = 'verilog_lifetime'

ID_verilog_logical_equality: str = 'verilog_logical_equality'

ID_verilog_logical_inequality: str = 'verilog_logical_inequality'

ID_verilog_wildcard_equality: str = 'verilog_wildcard_equality'

ID_verilog_wildcard_inequality: str = 'verilog_wildcard_inequality'

ID_verilog_lshl: str = 'verilog_lshl'

ID_verilog_ashl: str = 'verilog_ashl'

ID_verilog_lshr: str = 'verilog_lshr'

ID_verilog_ashr: str = 'verilog_ashr'

ID_verilog_explicit_const_cast: str = 'verilog_explicit_const_cast'

ID_verilog_explicit_signing_cast: str = 'verilog_explicit_signing_cast'

ID_verilog_explicit_size_cast: str = 'verilog_explicit_size_cast'

ID_verilog_explicit_type_cast: str = 'verilog_explicit_type_cast'

ID_verilog_implicit_typecast: str = 'verilog_implicit_typecast'

ID_verilog_inside: str = 'verilog_inside'

ID_verilog_based_unsized_literal: str = 'verilog_based_unsized_literal'

ID_verilog_unbased_unsized_literal: str = 'verilog_unbased_unsized_literal'

ID_verilog_unique: str = 'verilog_unique'

ID_verilog_unique0: str = 'verilog_unique0'

ID_verilog_port_expression: str = 'verilog_port_expression'

ID_verilog_priority: str = 'verilog_priority'

ID_verilog_queue: str = 'verilog_queue'

ID_verilog_dynamic_array: str = 'verilog_dynamic_array'

ID_verilog_module_instance: str = 'verilog_module_instance'

ID_verilog_instantiation: str = 'verilog_instantiation'

ID_verilog_defparams: str = 'verilog_defparams'

ID_verilog_interface_port_assignment: str = 'verilog_interface_port_assignment'

ID_C_verilog_interface_type: str = '#verilog_interface_type'

ID_C_verilog_interface_port: str = '#verilog_interface_port'

ID_C_verilog_construct_number: str = '#verilog_construct_number'

ID_verilog_new: str = 'verilog_new'

ID_verilog_no_direction: str = 'verilog_no_direction'

ID_verilog_non_indexed_part_select: str = 'verilog_non_indexed_part_select'

ID_verilog_indexed_part_select_plus: str = 'verilog_indexed_part_select_plus'

ID_verilog_indexed_part_select_minus: str = 'verilog_indexed_part_select_minus'

ID_verilog_past: str = 'verilog_past'

ID_verilog_property: str = 'verilog_property'

ID_verilog_property_declaration: str = 'verilog_property_declaration'

ID_verilog_scope_prefix: str = 'verilog_scope_prefix'

ID_verilog_sequence_declaration: str = 'verilog_sequence_declaration'

ID_verilog_sequence: str = 'verilog_sequence'

ID_verilog_tagged_union: str = 'verilog_tagged_union'

ID_verilog_tf_source: str = 'verilog_tf_source'

ID_verilog_value_range: str = 'verilog_value_range'

ID_verilog_void: str = 'verilog_void'

ID_verilog_streaming_concatenation_left_to_right: str = 'verilog_streaming_concatenation_left_to_right'

ID_verilog_streaming_concatenation_right_to_left: str = 'verilog_streaming_concatenation_right_to_left'

ID_verilog_chandle: str = 'verilog_chandle'

ID_verilog_null: str = 'verilog_null'

ID_verilog_event: str = 'verilog_event'

ID_verilog_event_trigger: str = 'verilog_event_trigger'

ID_verilog_nonblocking_event_trigger: str = 'verilog_nonblocking_event_trigger'

ID_verilog_string: str = 'verilog_string'

ID_verilog_sva_property: str = 'verilog_sva_property'

ID_verilog_sva_sequence: str = 'verilog_sva_sequence'

ID_reg: str = 'reg'

ID_macromodule: str = 'macromodule'

ID_output_register: str = 'output_register'

ID_inout: str = 'inout'

ID_verilog_bind_directive: str = 'verilog_bind_directive'

ID_verilog_bind_directives: str = 'verilog_bind_directives'

ID_verilog_bit_select: str = 'verilog_bit_select'

ID_generate_block: str = 'generate_block'

ID_generate_skip: str = 'generate_skip'

ID_generate_if: str = 'generate_if'

ID_generate_for: str = 'generate_for'

ID_generate_assign: str = 'generate_assign'

ID_hierarchical_identifier: str = 'hierarchical_identifier'

ID_forever: str = 'forever'

ID_case_item: str = 'case_item'

ID_negedge: str = 'negedge'

ID_verilog_edge: str = 'verilog_edge'

ID_verilog_event_iff: str = 'verilog_event_iff'

ID_posedge: str = 'posedge'

ID_event_guard: str = 'event_guard'

ID_verilog_star_event: str = 'verilog_star_event'

ID_verilog_checker: str = 'verilog_checker'

ID_verilog_clocking: str = 'verilog_clocking'

ID_verilog_cycle_delay: str = 'verilog_cycle_delay'

ID_delay: str = 'delay'

ID_verilog_non_blocking_assign: str = 'verilog_non_blocking_assign'

ID_verilog_blocking_assign: str = 'verilog_blocking_assign'

ID_verilog_blocking_assign_plus: str = 'verilog_blocking_assign_plus'

ID_verilog_blocking_assign_minus: str = 'verilog_blocking_assign_minus'

ID_verilog_blocking_assign_mult: str = 'verilog_blocking_assign_mult'

ID_verilog_blocking_assign_div: str = 'verilog_blocking_assign_div'

ID_verilog_blocking_assign_mod: str = 'verilog_blocking_assign_mod'

ID_verilog_blocking_assign_bitand: str = 'verilog_blocking_assign_bitand'

ID_verilog_blocking_assign_bitor: str = 'verilog_blocking_assign_bitor'

ID_verilog_blocking_assign_bitxor: str = 'verilog_blocking_assign_bitxor'

ID_verilog_blocking_assign_lshr: str = 'verilog_blocking_assign_lshr'

ID_verilog_blocking_assign_lshl: str = 'verilog_blocking_assign_lshl'

ID_verilog_blocking_assign_ashr: str = 'verilog_blocking_assign_ashr'

ID_verilog_blocking_assign_ashl: str = 'verilog_blocking_assign_ashl'

ID_verilog_case_generate: str = 'verilog_case_generate'

ID_verilog_case_generate_item: str = 'verilog_case_generate_item'

ID_release: str = 'release'

ID_force: str = 'force'

ID_deassign: str = 'deassign'

ID_continuous_assign: str = 'continuous_assign'

ID_procedural_continuous_assign: str = 'procedural_continuous_assign'

ID_wait: str = 'wait'

ID_verilog_assertion_item: str = 'verilog_assertion_item'

ID_verilog_smv_eventually: str = 'verilog_smv_eventually'

ID_verilog_smv_using: str = 'verilog_smv_using'

ID_verilog_immediate_assert: str = 'verilog_immediate_assert'

ID_verilog_immediate_assume: str = 'verilog_immediate_assume'

ID_verilog_immediate_cover: str = 'verilog_immediate_cover'

ID_verilog_assert_property: str = 'verilog_assert_property'

ID_verilog_assume_property: str = 'verilog_assume_property'

ID_verilog_cover_property: str = 'verilog_cover_property'

ID_verilog_cover_sequence: str = 'verilog_cover_sequence'

ID_verilog_covergroup: str = 'verilog_covergroup'

ID_verilog_restrict_property: str = 'verilog_restrict_property'

ID_verilog_expect_property: str = 'verilog_expect_property'

ID_verilog_smv_assert: str = 'verilog_smv_assert'

ID_verilog_smv_assume: str = 'verilog_smv_assume'

ID_verilog_always: str = 'verilog_always'

ID_verilog_always_comb: str = 'verilog_always_comb'

ID_verilog_always_ff: str = 'verilog_always_ff'

ID_verilog_always_latch: str = 'verilog_always_latch'

ID_verilog_sva_named_property: str = 'verilog_sva_named_property'

ID_verilog_sva_named_sequence: str = 'verilog_sva_named_sequence'

ID_verilog_named_port_connection: str = 'verilog_named_port_connection'

ID_verilog_wildcard_port_connection: str = 'verilog_wildcard_port_connection'

ID_verilog_implicit_port_connection: str = 'verilog_implicit_port_connection'

ID_verilog_final: str = 'verilog_final'

ID_initial: str = 'initial'

ID_verilog_label_statement: str = 'verilog_label_statement'

ID_disable: str = 'disable'

ID_fork: str = 'fork'

ID_verilog_join_keyword: str = 'verilog_join_keyword'

ID_verilog_join: str = 'verilog_join'

ID_verilog_join_any: str = 'verilog_join_any'

ID_verilog_join_none: str = 'verilog_join_none'

ID_instance: str = 'instance'

ID_named_parameter_assignment: str = 'named_parameter_assignment'

ID_parameter_assignment: str = 'parameter_assignment'

ID_parameter_assignments: str = 'parameter_assignments'

ID_parameter_override: str = 'parameter_override'

ID_rpmos: str = 'rpmos'

ID_pmos: str = 'pmos'

ID_nmos: str = 'nmos'

ID_notif1: str = 'notif1'

ID_notif0: str = 'notif0'

ID_buf: str = 'buf'

ID_rnmos: str = 'rnmos'

ID_bufif0: str = 'bufif0'

ID_bufif1: str = 'bufif1'

ID_cmos: str = 'cmos'

ID_rcmos: str = 'rcmos'

ID_pullup: str = 'pullup'

ID_inst_builtin: str = 'inst_builtin'

ID_pulldown: str = 'pulldown'

ID_verilog_attribute: str = 'verilog_attribute'

ID_verilog_attributes: str = 'verilog_attributes'

ID_task: str = 'task'

ID_trior: str = 'trior'

ID_wor: str = 'wor'

ID_supply0: str = 'supply0'

ID_supply1: str = 'supply1'

ID_tri0: str = 'tri0'

ID_triand: str = 'triand'

ID_tri: str = 'tri'

ID_tri1: str = 'tri1'

ID_wire: str = 'wire'

ID_uwire: str = 'uwire'

ID_wand: str = 'wand'

ID_automatic: str = 'automatic'

ID_C_verilog_unsized: str = '#verilog_unsized'

ID_C_verilog_type: str = '#verilog_type'

ID_C_verilog_aval_bval: str = '#verilog_aval_bval'

ID_verilog_enum: str = 'verilog_enum'

ID_verilog_packed: str = 'verilog_packed'

ID_verilog_packed_array: str = 'verilog_packed_array'

ID_C_verilog_vector_type: str = '#verilog_vector_type'

ID_verilog_type_reference: str = 'verilog_type_reference'

ID_verilog_unpacked_array: str = 'verilog_unpacked_array'

ID_enum_names: str = 'enum_names'

ID_var: str = 'var'

ID_trireg: str = 'trireg'

ID_local_parameter_decl: str = 'local_parameter_decl'

ID_parameter_decl: str = 'parameter_decl'

ID_verilog_specparam_decl: str = 'verilog_specparam_decl'

ID_set_genvars: str = 'set_genvars'

ID_verilog_let: str = 'verilog_let'

ID_verilog_untyped: str = 'verilog_untyped'

ID_verilog_genvar: str = 'verilog_genvar'

ID_verilog_genvar_decl: str = 'verilog_genvar_decl'

ID_verilog_shortreal: str = 'verilog_shortreal'

ID_verilog_real: str = 'verilog_real'

ID_verilog_realtime: str = 'verilog_realtime'

ID_verilog_shortint: str = 'verilog_shortint'

ID_verilog_int: str = 'verilog_int'

ID_verilog_longint: str = 'verilog_longint'

ID_verilog_byte: str = 'verilog_byte'

ID_verilog_bit: str = 'verilog_bit'

ID_verilog_logic: str = 'verilog_logic'

ID_verilog_ref: str = 'verilog_ref'

ID_verilog_reg: str = 'verilog_reg'

ID_verilog_integer: str = 'verilog_integer'

ID_verilog_time: str = 'verilog_time'

ID_verilog_timeunit: str = 'verilog_timeunit'

ID_verilog_timeprecision: str = 'verilog_timeprecision'

ID_verilog_iff: str = 'verilog_iff'

ID_verilog_implies: str = 'verilog_implies'

ID_offset: str = 'offset'

ID_specify: str = 'specify'

ID_x: str = 'x'

ID_z: str = 'z'

ID_verilog_empty_item: str = 'verilog_empty_item'

ID_verilog_import: str = 'verilog_import'

ID_verilog_import_item: str = 'verilog_import_item'

ID_verilog_interface: str = 'verilog_interface'

ID_verilog_virtual_interface: str = 'verilog_virtual_interface'

ID_verilog_modport_declaration: str = 'verilog_modport_declaration'

ID_verilog_modport_item: str = 'verilog_modport_item'

ID_verilog_modport: str = 'verilog_modport'

ID_verilog_class: str = 'verilog_class'

ID_verilog_class_type: str = 'verilog_class_type'

ID_verilog_constraint: str = 'verilog_constraint'

ID_verilog_extends: str = 'verilog_extends'

ID_verilog_implements: str = 'verilog_implements'

ID_verilog_module: str = 'verilog_module'

ID_verilog_package: str = 'verilog_package'

ID_verilog_package_import: str = 'verilog_package_import'

ID_verilog_package_scope: str = 'verilog_package_scope'

ID_verilog_parameter_port_decls: str = 'verilog_parameter_port_decls'

ID_verilog_program: str = 'verilog_program'

ID_verilog_udp: str = 'verilog_udp'

ID_module_identifier: str = 'module_identifier'

ID_module_items: str = 'module_items'

ID_module_source: str = 'module_source'

ID_named_block: str = 'named_block'

ID_primitive_module_instance: str = 'primitive_module_instance'

ID_all: str = 'all'

ID_port: str = 'port'

ID_reference: str = 'reference'

ID_entity: str = 'entity'

ID_signal: str = 'signal'

ID_component: str = 'component'

ID_process: str = 'process'

ID_when: str = 'when'

ID_operands: str = 'operands'

ID_VHDL: str = 'VHDL'

ID_init: str = 'init'

ID_incomplete_array: str = 'incomplete_array'

ID_next_symbol: str = 'next_symbol'

ID_clog2: str = 'clog2'

ID_to_be_elaborated: str = 'to_be_elaborated'

ID_elaborating: str = 'elaborating'

ID_derive_from_value: str = 'derive_from_value'

ID_variables: str = 'variables'

ID_block_id: str = 'block_id'

ID_vhdl_signal_assign: str = 'vhdl_signal_assign'

ID_vhdl_selected_assign: str = 'vhdl_selected_assign'

ID_vhdl_indexed: str = 'vhdl_indexed'

ID_vhdl_slice: str = 'vhdl_slice'

ID_vhdl_attribute: str = 'vhdl_attribute'

ID_vhdl_qualified: str = 'vhdl_qualified'

ID_vhdl_aggregate: str = 'vhdl_aggregate'

ID_vhdl_element_association: str = 'vhdl_element_association'

ID_vhdl_association: str = 'vhdl_association'

ID_vhdl_subtype_indication: str = 'vhdl_subtype_indication'

ID_vhdl_type_decl: str = 'vhdl_type_decl'

ID_vhdl_subtype_decl: str = 'vhdl_subtype_decl'

ID_vhdl_function: str = 'vhdl_function'

ID_vhdl_procedure: str = 'vhdl_procedure'

ID_vhdl_physical: str = 'vhdl_physical'

ID_vhdl_bit_string: str = 'vhdl_bit_string'

ID_vhdl_exit: str = 'vhdl_exit'

ID_vhdl_next: str = 'vhdl_next'

ID_vhdl_open: str = 'vhdl_open'

ID_vhdl_use: str = 'vhdl_use'

ID_vhdl_library: str = 'vhdl_library'

ID_vhdl_package: str = 'vhdl_package'

ID_vhdl_package_body: str = 'vhdl_package_body'

ID_vhdl_declarators: str = 'vhdl_declarators'

ID_vhdl_sensitivity: str = 'vhdl_sensitivity'

ID_vhdl_generics: str = 'vhdl_generics'

ID_vhdl_generic_map: str = 'vhdl_generic_map'

ID_vhdl_port_map: str = 'vhdl_port_map'

ID_vhdl_choices: str = 'vhdl_choices'

ID_vhdl_others: str = 'vhdl_others'

ID_vhdl_downto: str = 'vhdl_downto'

ID_vhdl_buffer: str = 'vhdl_buffer'

ID_vhdl_report: str = 'vhdl_report'

ID_vhdl_severity: str = 'vhdl_severity'

ID_vhdl_formal: str = 'vhdl_formal'

ID_vhdl_actual: str = 'vhdl_actual'

ID_vhdl_loop_variable: str = 'vhdl_loop_variable'

ID_vhdl_range_constraint: str = 'vhdl_range_constraint'

ID_vhdl_index_constraint: str = 'vhdl_index_constraint'

ID_vhdl_unconstrained: str = 'vhdl_unconstrained'

ID_vhdl_pure: str = 'vhdl_pure'

ID_vhdl_impure: str = 'vhdl_impure'

ID_vhdl_variable: str = 'vhdl_variable'

ID_vhdl_rem: str = 'vhdl_rem'

ID_vhdl_event: str = 'vhdl_event'

ID_vhdl_rising_edge: str = 'vhdl_rising_edge'

ID_vhdl_falling_edge: str = 'vhdl_falling_edge'

ID_vhdl_enumeration: str = 'vhdl_enumeration'

ID_vhdl_integer: str = 'vhdl_integer'

ID_vhdl_array: str = 'vhdl_array'

ID_vhdl_index_type: str = 'vhdl_index_type'

ID_vhdl_record: str = 'vhdl_record'

ID_vhdl_base_type: str = 'vhdl_base_type'

ID_vhdl_left: str = 'vhdl_left'

ID_vhdl_right: str = 'vhdl_right'

ID_vhdl_direction: str = 'vhdl_direction'

ID_C_vhdl_type: str = '#vhdl_type'

ID_C_vhdl_element: str = '#vhdl_element'

ID_C_vhdl_left: str = '#vhdl_left'

ID_C_vhdl_right: str = '#vhdl_right'

ID_C_vhdl_direction: str = '#vhdl_direction'

ID_vhdl_sla: str = 'vhdl_sla'

ID_vhdl_overloaded_literal: str = 'vhdl_overloaded_literal'

ID_vhdl_file_declaration: str = 'vhdl_file_declaration'

ID_vhdl_file_type: str = 'vhdl_file_type'

ID_vhdl_access_type: str = 'vhdl_access_type'

ID_vhdl_file: str = 'vhdl_file'

ID_vhdl_access: str = 'vhdl_access'

ID_vhdl_physical_type: str = 'vhdl_physical_type'

ID_vhdl_after: str = 'vhdl_after'

ID_vhdl_timeout: str = 'vhdl_timeout'

ID_vhdl_guard: str = 'vhdl_guard'

ID_vhdl_allocator: str = 'vhdl_allocator'

ID_vhdl_disconnect: str = 'vhdl_disconnect'

ID_vhdl_group: str = 'vhdl_group'

ID_vhdl_block: str = 'vhdl_block'

ID_vhdl_waveform: str = 'vhdl_waveform'

ID_vhdl_resolution: str = 'vhdl_resolution'

ID_vhdl_configuration: str = 'vhdl_configuration'

ID_verilog_forward_type: str = 'verilog_forward_type'

ID_requires: str = 'requires'

class irept:
    @overload
    def __init__(self) -> None: ...

    @overload
    def __init__(self, id: str) -> None: ...

    def id(self) -> str: ...

    def is_nil(self) -> bool: ...

    def is_not_nil(self) -> bool: ...

    def get_sub(self) -> list[irept]: ...

    def get_named_sub(self) -> dict: ...

    def find(self, name: str) -> irept: ...

    def get(self, name: str) -> str: ...

    def get_bool(self, name: str) -> bool: ...

    def get_size_t(self, name: str) -> int: ...

    def get_long_long(self, name: str) -> int: ...

    def set(self, name: str, value: str) -> None: ...

    def add(self, name: str, sub: irept) -> None: ...

    def remove(self, name: str) -> None: ...

    def pretty(self, indent: int = 0, max_indent: int = 0) -> str: ...

    def full_eq(self, other: irept) -> bool: ...

    @staticmethod
    def is_comment(name: str) -> bool: ...

    def __eq__(self, other: object, /) -> bool: ...

    def __ne__(self, other: object, /) -> bool: ...

    def __hash__(self) -> int: ...

    def __repr__(self) -> str: ...

class typet(irept):
    def __init__(self, id: str) -> None: ...

    def __str__(self) -> str: ...

    def __repr__(self) -> str: ...

class source_locationt(irept):
    def get_file(self) -> str: ...

    def get_line(self) -> str: ...

    def get_column(self) -> str: ...

    def get_comment(self) -> str: ...

    def get_property_id(self) -> str: ...

    def get_property_class(self) -> str: ...

    def __str__(self) -> str: ...

class exprt(irept):
    @overload
    def __init__(self, id: str) -> None: ...

    @overload
    def __init__(self, id: str, type: typet, operands: Sequence[exprt] = []) -> None: ...

    def type(self) -> typet: ...

    def operands(self) -> list[exprt]: ...

    def has_operands(self) -> bool: ...

    def find_expr(self, name: str) -> exprt: ...

    def source_location(self) -> source_locationt: ...

    def is_constant(self) -> bool: ...

    def is_boolean(self) -> bool: ...

    def __str__(self) -> str: ...

    def __repr__(self) -> str: ...

class symbol_exprt(exprt):
    def __init__(self, identifier: str, type: typet) -> None: ...

    def identifier(self) -> str: ...

def to_symbol_expr(x: exprt) -> symbol_exprt: ...

class nondet_symbol_exprt(exprt):
    def get_identifier(self) -> str: ...

def to_nondet_symbol_expr(x: exprt) -> nondet_symbol_exprt: ...

class constant_exprt(exprt):
    def __init__(self, value: str, type: typet) -> None: ...

    def get_value(self) -> str: ...

def to_constant_expr(x: exprt) -> constant_exprt: ...

class typecast_exprt(exprt):
    def op(self) -> exprt: ...

def to_typecast_expr(x: exprt) -> typecast_exprt: ...

class if_exprt(exprt):
    def cond(self) -> exprt: ...

    def true_case(self) -> exprt: ...

    def false_case(self) -> exprt: ...

def to_if_expr(x: exprt) -> if_exprt: ...

class index_exprt(exprt):
    def array(self) -> exprt: ...

    def index(self) -> exprt: ...

def to_index_expr(x: exprt) -> index_exprt: ...

class member_exprt(exprt):
    def compound(self) -> exprt: ...

    def get_component_name(self) -> str: ...

def to_member_expr(x: exprt) -> member_exprt: ...

class address_of_exprt(exprt):
    def object(self) -> exprt: ...

def to_address_of_expr(x: exprt) -> address_of_exprt: ...

class dereference_exprt(exprt):
    def pointer(self) -> exprt: ...

def to_dereference_expr(x: exprt) -> dereference_exprt: ...

class side_effect_exprt(exprt):
    def get_statement(self) -> str: ...

def to_side_effect_expr(x: exprt) -> side_effect_exprt: ...

class with_exprt(exprt):
    def old(self) -> exprt: ...

    def where(self) -> exprt: ...

    def new_value(self) -> exprt: ...

def to_with_expr(x: exprt) -> with_exprt: ...

class prophecy_r_or_w_ok_exprt(exprt):
    def pointer(self) -> exprt: ...

    def size(self) -> exprt: ...

    def lower(self, ns: namespacet) -> exprt: ...

def to_prophecy_r_or_w_ok_expr(x: exprt) -> prophecy_r_or_w_ok_exprt: ...

class lambda_exprt(exprt):
    def variables(self) -> list[symbol_exprt]: ...

    def where(self) -> exprt: ...

def to_lambda_expr(x: exprt) -> lambda_exprt: ...

class bool_typet(typet):
    def __init__(self) -> None: ...

def to_bool_type(x: typet) -> bool_typet: ...

class bitvector_typet(typet):
    def get_width(self) -> int: ...

def to_bitvector_type(x: typet) -> bitvector_typet: ...

class integer_bitvector_typet(bitvector_typet):
    def smallest(self) -> int: ...

    def largest(self) -> int: ...

def to_integer_bitvector_type(x: typet) -> integer_bitvector_typet: ...

class signedbv_typet(integer_bitvector_typet):
    def __init__(self, width: int) -> None: ...

def to_signedbv_type(x: typet) -> signedbv_typet: ...

class unsignedbv_typet(integer_bitvector_typet):
    def __init__(self, width: int) -> None: ...

def to_unsignedbv_type(x: typet) -> unsignedbv_typet: ...

class c_bool_typet(bitvector_typet):
    pass

def to_c_bool_type(x: typet) -> c_bool_typet: ...

class pointer_typet(bitvector_typet):
    def base_type(self) -> typet: ...

def to_pointer_type(x: typet) -> pointer_typet: ...

class array_typet(typet):
    def size(self) -> exprt: ...

    def element_type(self) -> typet: ...

    def index_type(self) -> typet: ...

    def is_complete(self) -> bool: ...

def to_array_type(x: typet) -> array_typet: ...

class componentt(exprt):
    def get_name(self) -> str: ...

    def get_base_name(self) -> str: ...

class struct_union_typet(typet):
    def components(self) -> list[componentt]: ...

    def get_tag(self) -> str: ...

def to_struct_union_type(x: typet) -> struct_union_typet: ...

class struct_typet(struct_union_typet):
    pass

def to_struct_type(x: typet) -> struct_typet: ...

class union_typet(struct_union_typet):
    pass

def to_union_type(x: typet) -> union_typet: ...

class tag_typet(typet):
    def get_identifier(self) -> str: ...

def to_tag_type(x: typet) -> tag_typet: ...

class struct_tag_typet(tag_typet):
    pass

def to_struct_tag_type(x: typet) -> struct_tag_typet: ...

class union_tag_typet(tag_typet):
    pass

def to_union_tag_type(x: typet) -> union_tag_typet: ...

class c_enum_tag_typet(tag_typet):
    pass

def to_c_enum_tag_type(x: typet) -> c_enum_tag_typet: ...

class c_enum_typet(typet):
    def underlying_type(self) -> typet: ...

def to_c_enum_type(x: typet) -> c_enum_typet: ...

class parametert(exprt):
    def get_identifier(self) -> str: ...

    def get_base_name(self) -> str: ...

class code_typet(typet):
    def parameters(self) -> list[parametert]: ...

    def return_type(self) -> typet: ...

    def has_ellipsis(self) -> bool: ...

def to_code_type(x: typet) -> code_typet: ...

class code_with_contract_typet(code_typet):
    def has_contract(self) -> bool: ...

    def c_requires(self) -> list[exprt]: ...

    def c_ensures(self) -> list[exprt]: ...

    def c_assigns(self) -> list[exprt]: ...

    def c_frees(self) -> list[exprt]: ...

def to_code_with_contract_type(x: typet) -> code_with_contract_typet: ...

class transt(exprt):
    def init(self) -> exprt: ...

    def invar(self) -> exprt: ...

    def trans(self) -> exprt: ...

def to_trans_expr(x: exprt) -> transt: ...

def bvrep2integer(value: str, width: int, is_signed: bool) -> int: ...

def integer2bvrep(value: int, width: int) -> str: ...

def from_integer(value: int, type: typet) -> constant_exprt: ...

def numeric_cast(expr: exprt) -> int | None:
    """The integer value of a constant expression, or None."""

class symbolt:
    @property
    def name(self) -> str: ...

    @property
    def base_name(self) -> str: ...

    @property
    def pretty_name(self) -> str: ...

    @property
    def module(self) -> str: ...

    @property
    def mode(self) -> str: ...

    @property
    def type(self) -> typet: ...

    @property
    def value(self) -> exprt: ...

    @property
    def location(self) -> source_locationt: ...

    @property
    def is_type(self) -> bool: ...

    @property
    def is_macro(self) -> bool: ...

    @property
    def is_exported(self) -> bool: ...

    @property
    def is_input(self) -> bool: ...

    @property
    def is_output(self) -> bool: ...

    @property
    def is_state_var(self) -> bool: ...

    @property
    def is_property(self) -> bool: ...

    @property
    def is_static_lifetime(self) -> bool: ...

    @property
    def is_thread_local(self) -> bool: ...

    @property
    def is_lvalue(self) -> bool: ...

    @property
    def is_file_local(self) -> bool: ...

    @property
    def is_extern(self) -> bool: ...

    @property
    def is_volatile(self) -> bool: ...

    @property
    def is_parameter(self) -> bool: ...

    @property
    def is_auxiliary(self) -> bool: ...

    @property
    def is_weak(self) -> bool: ...

    def is_function(self) -> bool: ...

    def symbol_expr(self) -> symbol_exprt: ...

    def __repr__(self) -> str: ...

class symbol_tablet:
    def __len__(self) -> int: ...

    def __contains__(self, name: str) -> bool: ...

    def has_symbol(self, name: str) -> bool: ...

    def __getitem__(self, name: str) -> symbolt: ...

    def lookup(self, name: str) -> symbolt | None: ...

    def keys(self) -> list[str]: ...

    def __iter__(self) -> Iterator[str]: ...

class namespacet:
    def __init__(self, symbol_table: symbol_tablet) -> None: ...

    def lookup(self, name: str) -> symbolt: ...

    @overload
    def follow_tag(self, type: struct_tag_typet) -> typet: ...

    @overload
    def follow_tag(self, type: union_tag_typet) -> typet: ...

    @overload
    def follow_tag(self, type: c_enum_tag_typet) -> typet: ...

@overload
def from_expr(ns: namespacet, identifier: str, expr: exprt) -> str: ...

@overload
def from_expr(expr: exprt) -> str: ...

@overload
def from_type(ns: namespacet, identifier: str, type: typet) -> str: ...

@overload
def from_type(type: typet) -> str: ...

def pointer_offset_bits(type: typet, ns: namespacet) -> int | None:
    """Size of `type` in bits (CBMC's layout)."""

def pointer_offset_size(type: typet, ns: namespacet) -> int | None:
    """Size of `type` in bytes."""

def member_offset_bits(type: struct_typet, member: str, ns: namespacet) -> int | None: ...

def member_offset(type: struct_typet, member: str, ns: namespacet) -> int | None:
    """Offset in bytes."""

def size_of_expr(type: typet, ns: namespacet) -> exprt | None:
    """`sizeof(type)` as an expression (also for variable-length arrays)."""

def find_symbols(expr: exprt) -> list[symbol_exprt]: ...

def find_symbol_identifiers(expr: exprt) -> set[str]: ...

class goto_program_instruction_typet(enum.Enum):
    NO_INSTRUCTION_TYPE = 0

    GOTO = 1

    ASSUME = 2

    ASSERT = 3

    OTHER = 4

    SKIP = 5

    START_THREAD = 6

    END_THREAD = 7

    LOCATION = 8

    END_FUNCTION = 9

    ATOMIC_BEGIN = 10

    ATOMIC_END = 11

    SET_RETURN_VALUE = 12

    ASSIGN = 13

    DECL = 14

    DEAD = 15

    FUNCTION_CALL = 16

    THROW = 17

    CATCH = 18

    INCOMPLETE_GOTO = 19

NO_INSTRUCTION_TYPE: goto_program_instruction_typet = goto_program_instruction_typet.NO_INSTRUCTION_TYPE

GOTO: goto_program_instruction_typet = goto_program_instruction_typet.GOTO

ASSUME: goto_program_instruction_typet = goto_program_instruction_typet.ASSUME

ASSERT: goto_program_instruction_typet = goto_program_instruction_typet.ASSERT

OTHER: goto_program_instruction_typet = goto_program_instruction_typet.OTHER

SKIP: goto_program_instruction_typet = goto_program_instruction_typet.SKIP

START_THREAD: goto_program_instruction_typet = goto_program_instruction_typet.START_THREAD

END_THREAD: goto_program_instruction_typet = goto_program_instruction_typet.END_THREAD

LOCATION: goto_program_instruction_typet = goto_program_instruction_typet.LOCATION

END_FUNCTION: goto_program_instruction_typet = goto_program_instruction_typet.END_FUNCTION

ATOMIC_BEGIN: goto_program_instruction_typet = goto_program_instruction_typet.ATOMIC_BEGIN

ATOMIC_END: goto_program_instruction_typet = goto_program_instruction_typet.ATOMIC_END

SET_RETURN_VALUE: goto_program_instruction_typet = goto_program_instruction_typet.SET_RETURN_VALUE

ASSIGN: goto_program_instruction_typet = goto_program_instruction_typet.ASSIGN

DECL: goto_program_instruction_typet = goto_program_instruction_typet.DECL

DEAD: goto_program_instruction_typet = goto_program_instruction_typet.DEAD

FUNCTION_CALL: goto_program_instruction_typet = goto_program_instruction_typet.FUNCTION_CALL

THROW: goto_program_instruction_typet = goto_program_instruction_typet.THROW

CATCH: goto_program_instruction_typet = goto_program_instruction_typet.CATCH

INCOMPLETE_GOTO: goto_program_instruction_typet = goto_program_instruction_typet.INCOMPLETE_GOTO

class instructiont:
    def type(self) -> goto_program_instruction_typet: ...

    def code(self) -> exprt: ...

    def source_location(self) -> source_locationt: ...

    def has_condition(self) -> bool: ...

    def condition(self) -> exprt: ...

    def assign_lhs(self) -> exprt: ...

    def assign_rhs(self) -> exprt: ...

    def decl_symbol(self) -> symbol_exprt: ...

    def dead_symbol(self) -> symbol_exprt: ...

    def return_value(self) -> exprt: ...

    def call_function(self) -> exprt: ...

    def call_lhs(self) -> exprt: ...

    def call_arguments(self) -> list[exprt]: ...

    def get_other(self) -> exprt: ...

    @property
    def targets(self) -> list[instructiont]: ...

    def get_target(self) -> instructiont: ...

    def has_target(self) -> bool: ...

    @property
    def incoming_edges(self) -> list[instructiont]: ...

    def is_target(self) -> bool: ...

    def is_backwards_goto(self) -> bool: ...

    @property
    def labels(self) -> list[str]: ...

    @property
    def location_number(self) -> int: ...

    @property
    def loop_number(self) -> int: ...

    @property
    def target_number(self) -> int: ...

    def is_goto(self) -> bool: ...

    def is_set_return_value(self) -> bool: ...

    def is_assign(self) -> bool: ...

    def is_function_call(self) -> bool: ...

    def is_throw(self) -> bool: ...

    def is_catch(self) -> bool: ...

    def is_skip(self) -> bool: ...

    def is_location(self) -> bool: ...

    def is_other(self) -> bool: ...

    def is_decl(self) -> bool: ...

    def is_dead(self) -> bool: ...

    def is_assume(self) -> bool: ...

    def is_assert(self) -> bool: ...

    def is_atomic_begin(self) -> bool: ...

    def is_atomic_end(self) -> bool: ...

    def is_start_thread(self) -> bool: ...

    def is_end_thread(self) -> bool: ...

    def is_end_function(self) -> bool: ...

    def is_incomplete_goto(self) -> bool: ...

    def to_string(self) -> str: ...

    def __str__(self) -> str: ...

    def __eq__(self, other: object, /) -> bool: ...

    def __ne__(self, other: object, /) -> bool: ...

    def __hash__(self) -> int: ...

class goto_programt:
    @property
    def instructions(self) -> list[instructiont]: ...

    def get_successors(self, instruction: instructiont) -> list[instructiont]: ...

    def get_end_function(self) -> instructiont: ...

    def empty(self) -> bool: ...

    def compute_incoming_edges(self) -> None: ...

    def compute_target_numbers(self) -> None: ...

    def compute_location_numbers(self) -> None: ...

    def compute_loop_numbers(self) -> None: ...

    def update(self) -> None: ...

    def __len__(self) -> int: ...

    def __str__(self) -> str: ...

class goto_functiont:
    @property
    def body(self) -> goto_programt: ...

    @property
    def parameter_identifiers(self) -> list[str]: ...

    def is_hidden(self) -> bool: ...

    def body_available(self) -> bool: ...

class goto_functionst:
    @property
    def function_map(self) -> dict[str, goto_functiont]:
        """A dict snapshot: function name -> goto_functiont (by reference)."""

    def update(self) -> None: ...

    def compute_location_numbers(self) -> None: ...

    @staticmethod
    def entry_point() -> str: ...

class goto_modelt:
    @property
    def symbol_table(self) -> symbol_tablet: ...

    @property
    def goto_functions(self) -> goto_functionst: ...

    def validate(self) -> None: ...

def natural_loops(program: goto_programt) -> dict[instructiont, list[instructiont]]:
    """Loop head -> the instructions of its natural loop, in program order."""

def read_goto_binary(path: str) -> goto_modelt: ...

def is_goto_binary(path: str) -> bool: ...

def initialize_goto_model(files: Sequence[str], options: dict = {}) -> goto_modelt:
    """
    Compile (preprocess, parse, typecheck, link, goto-convert) source files in-process, as `cbmc file.c` does. `options` become CBMC optionst, e.g. ``{'function': 'foo'}`` to pick the entry point.
    """

def write_goto_binary(path: str, model: goto_modelt) -> None: ...

def remove_returns(model: goto_modelt) -> None:
    """Replace SET_RETURN_VALUE by assignments to `<function>#return_value`."""

def restore_returns(model: goto_modelt) -> None: ...

def remove_function_pointers(model: goto_modelt, only_remove_const_fps: bool = False) -> None: ...

def goto_inline(model: goto_modelt, adjust_function: bool = False) -> None: ...

def goto_partial_inline(model: goto_modelt, smallfunc_limit: int = 0, adjust_function: bool = False) -> None: ...

def remove_skip(model: goto_modelt) -> None: ...

def goto_check_c(options: dict, model: goto_modelt) -> None:
    """
    Add assertions for undefined behaviour, as `goto-instrument` does. Options use CBMC's names, e.g. ``{'bounds-check': True, 'signed-overflow-check': True, 'div-by-zero-check': True}``.
    """

def link_to_library(model: goto_modelt) -> None:
    """
    Add bodies for CBMC's C library models (malloc, memcpy, ...) that the program uses.
    """

def rewrite_rw_ok(model: goto_modelt) -> None:
    """
    Rewrite r_ok/w_ok/rw_ok into prophecy expressions that name the dead and deallocated objects, as cbmc does before symex.
    """

def ensure_one_backedge_per_target(model: goto_modelt) -> bool: ...

class loop_contract_configt:
    def __init__(self) -> None: ...

    @property
    def apply_loop_contracts(self) -> bool: ...

    @apply_loop_contracts.setter
    def apply_loop_contracts(self, arg: bool, /) -> None: ...

    @property
    def unwind_transformed_loops(self) -> bool: ...

    @unwind_transformed_loops.setter
    def unwind_transformed_loops(self, arg: bool, /) -> None: ...

    @property
    def check_side_effect(self) -> bool: ...

    @check_side_effect.setter
    def check_side_effect(self, arg: bool, /) -> None: ...

class code_contractst:
    def __init__(self, goto_model: goto_modelt, loop_contract_config: loop_contract_configt) -> None: ...

    def replace_calls(self, to_replace: Set[str]) -> None: ...

    def enforce_contracts(self, to_enforce: Set[str], to_exclude_from_nondet_init: Set[str] = ...) -> None: ...

    def apply_loop_contracts(self, to_exclude_from_nondet_init: Set[str] = ...) -> None: ...

class transition_systemt:
    @property
    def symbol_table(self) -> symbol_tablet: ...

    @property
    def main_symbol(self) -> symbolt: ...

    @property
    def trans_expr(self) -> transt: ...

    def state_variables(self) -> list[symbol_exprt]: ...

    def inputs(self) -> list[symbol_exprt]: ...

    def __str__(self) -> str: ...

def get_transition_system(files: Sequence[str], *, top: str | None = None, include_dirs: Sequence[str] = [], defines: Sequence[str] = []) -> transition_systemt:
    """
    Elaborate Verilog (.v) and SystemVerilog (.sv) files in-process. EBMC infers the top-level modules when top is None.
    """

def get_tla_transition_system(file: str, *, config: str | None = None, int_width: int | None = None, strict: bool = False) -> transition_systemt:
    """
    Translate a finite TLA+ model in-process. The TLC configuration defaults to the .cfg file next to the module; int_width defaults to 32.
    """

class class_hierarchy_entryt:
    @property
    def parents(self) -> list[str]: ...

    @property
    def children(self) -> list[str]: ...

    @property
    def is_abstract(self) -> bool: ...

class class_hierarchyt:
    def __init__(self, symbol_table: symbol_tablet) -> None: ...

    @property
    def class_map(self) -> dict[str, class_hierarchy_entryt]: ...

    def get_children_trans(self, id: str) -> list[str]: ...

    def get_parents_trans(self, id: str) -> list[str]: ...

    def __str__(self) -> str: ...

def initialize_java_goto_model(files: Sequence[str] = [], options: dict = {}, *, main_class: str | None = None, classpath: Sequence[str] = [], process: bool = True, stub_missing: bool = True) -> goto_modelt:
    """
    Load Java bytecode (.class, .jar, or main_class on classpath) into a goto_modelt using JBMC's lazy loader. When process=True (default), runs JBMC's Java lowering passes (instanceof, virtual dispatch, nondet, java_new, exceptions) while keeping SET_RETURN_VALUE intact.
    """

def remove_instanceof(model: goto_modelt, class_hierarchy: class_hierarchyt | None = None) -> None: ...

def remove_virtual_functions(model: goto_modelt, class_hierarchy: class_hierarchyt | None = None) -> None: ...

def remove_java_new(model: goto_modelt) -> None: ...

def remove_exceptions(model: goto_modelt, class_hierarchy: class_hierarchyt | None = None) -> None: ...

def replace_java_nondet(model: goto_modelt) -> None: ...

def label_properties(model: goto_modelt) -> None: ...
