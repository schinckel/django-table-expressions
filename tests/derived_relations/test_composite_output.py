from django.db import models
from django.test import SimpleTestCase
from django.utils.module_loading import import_string

from django_table_expressions import CompositeField


class CompositeOutputTests(SimpleTestCase):
    def test_nullability_reflects_components_and_survives_cloning(self) -> None:
        for left_null, right_null, expected in (
            (False, False, False),
            (True, False, True),
            (False, True, True),
            (True, True, True),
        ):
            for positional in (False, True):
                with self.subTest(
                    left_null=left_null, right_null=right_null, positional=positional
                ):
                    fields = (
                        models.IntegerField(name="a", null=left_null),
                        models.TextField(name="b", null=right_null),
                    )
                    output = (
                        CompositeField(*fields)
                        if positional
                        else CompositeField(a=fields[0], b=fields[1])
                    )
                    self.assertIs(output.null, expected)
                    self.assertIs(output.clone().null, expected)

    def test_non_field_components_raise_type_error(self) -> None:
        for invalid in (None, "not a field"):
            for positional in (False, True):
                with self.subTest(invalid=invalid, positional=positional):
                    with self.assertRaisesMessage(
                        TypeError, "CompositeField arguments must be Field instances"
                    ):
                        if positional:
                            CompositeField(models.IntegerField(name="a"), invalid)
                        else:
                            CompositeField(a=models.IntegerField(), b=invalid)

    def test_named_output_fields_are_copied(self) -> None:
        original = models.TextField(db_column="key")
        output = CompositeField(label=original, payload=models.JSONField())
        self.assertEqual([field.name for field in output.fields], ["label", "payload"])
        self.assertIsNot(output.fields[0], original)
        self.assertIsNone(original.name)

    def test_clone_preserves_names_types_and_physical_columns(self) -> None:
        output = CompositeField(
            label=models.TextField(db_column="key"), payload=models.JSONField()
        )
        clone = output.clone()
        self.assertEqual([field.name for field in clone.fields], ["label", "payload"])
        self.assertEqual(clone.fields[0].db_column, "key")
        self.assertIsNot(clone.fields[0], output.fields[0])
        _, path, args, kwargs = output.deconstruct()
        self.assertEqual(path, "django_table_expressions.CompositeField")
        restored = import_string(path)(*args, **kwargs)
        self.assertEqual(
            [field.name for field in restored.fields], ["label", "payload"]
        )
        self.assertEqual(restored.fields[0].db_column, "key")

    def test_not_a_concrete_model_field(self) -> None:
        field = CompositeField(a=models.IntegerField(), b=models.IntegerField())
        with self.assertRaises(TypeError):
            field.contribute_to_class(models.Model, "invalid")

    def test_invalid_output_shape(self) -> None:
        with self.assertRaises(ValueError):
            CompositeField(a=models.IntegerField())
        with self.assertRaises(ValueError):
            CompositeField(models.IntegerField(name="x"), models.TextField(name="x"))
