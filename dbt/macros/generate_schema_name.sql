{#- Use the custom schema exactly as written (staging, analytics) instead of
    prefixing it with the target schema, so Power BI sees a clean `analytics` schema. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
