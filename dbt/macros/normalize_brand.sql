{#- Brand (OEM) is the first word of the product title, mapped to a canonical name. -#}
{% macro normalize_brand(title_column) -%}
    case lower(split_part(trim({{ title_column }}), ' ', 1))
        when 'hp' then 'HP'
        when 'hewlett' then 'HP'
        when 'hewlett-packard' then 'HP'
        when 'asus' then 'Asus'
        when 'asustek' then 'Asus'
        when 'acer' then 'Acer'
        when 'lenovo' then 'Lenovo'
        when 'dell' then 'Dell'
        when 'msi' then 'MSI'
        when 'apple' then 'Apple'
        when 'macbook' then 'Apple'
        when 'huawei' then 'Huawei'
        when 'toshiba' then 'Toshiba'
        when 'samsung' then 'Samsung'
        when 'microsoft' then 'Microsoft'
        when 'razer' then 'Razer'
        when 'lg' then 'LG'
        when 'gigabyte' then 'Gigabyte'
        when '' then 'Unknown'
        else initcap(split_part(trim({{ title_column }}), ' ', 1))
    end
{%- endmacro %}
