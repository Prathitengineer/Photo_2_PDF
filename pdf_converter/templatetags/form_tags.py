from django import template

register = template.Library()

@register.filter
def get_item(form, photo_id):
    field_name = f'order_{photo_id}'
    return form[field_name]