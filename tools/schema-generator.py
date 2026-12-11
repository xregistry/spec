import argparse
import copy
import json
import os
import re
from jsonpointer import resolve_pointer

avro_generic_record_name = "GenericRecord"
avro_generic_record_qualified_name = "io.xregistry.GenericRecord"
avro_generic_record = {
  "type": "record",
  "name": avro_generic_record_name,
  "fields": [
    {
      "name": "object",
      "type": {
        "type": "map",
        "values": [
          "null",
          "boolean",
          "int",
          "long",
          "float",
          "double",
          "bytes",
          "string",
          {
            "type": "array",
            "items": [
              "null",
              "boolean",
              "int",
              "long",
              "float",
              "double",
              "bytes",
              "string",
              avro_generic_record_qualified_name
            ]
          },
          avro_generic_record_qualified_name
        ]
      }
    }
  ]
}


avro_type_mapping = {
    "string": {"type": "string"},
    "object": {"type": "record"},
    "map": {"type": { "type": "map"}},
    "uri": {"type": "string"},
    "url": {"type": "string"},
    "datetime": {"type": {"type":"int", "logicalType": "time-millis"}},
    "integer": {"type": "int"},
    "uinteger": {"type": "int"},
    "boolean": {"type": "boolean"},
    "array": {"type":{"type": "array", "items": ""}},
    "uritemplate": {"type": "string"},
    "binary": {"type": "bytes"},
    "timestamp": {"type": {"type":"int", "logicalType": "timestamp-millis"}},
    "any": {"type": avro_generic_record_qualified_name},
    "var": {"type": avro_generic_record_qualified_name},
    "xid": {"type": "string"}
}

json_type_mapping = {
    "string": {"type": "string"},
    "object": {"type": "object"},
    "map": {"type": "object"},
    "uri": {"type": "string", "format": "uri-reference"},
    "url": {"type": "string", "format": "uri-reference"},
    "xid": {"type": "string", "format": "uri-reference"},
    "datetime": {"type": "string", "format": "date-time"},
    "integer": {"type": "integer"},
    "uinteger": {"type": "integer", "minimum": 0},
    "boolean": {"type": "boolean"},
    "array": {"type": "array"},
    "uritemplate": {"type": "string", "format": "uri-template"},
    "binary": {"type": "string", "format": "base64"},
    "timestamp": {"type": "string", "format": "date-time"},
    "any": {},
    "var": {"type": "object"}
}

json_structure_type_mapping = {
    "string": "string",
    "uri": "uri",
    "url": "uri",
    "xid": "uri",
    "datetime": "datetime",
    "integer": "integer",
    "uinteger": "uint32",
    "boolean": "boolean",
    "uritemplate": "string",
    "binary": "binary",
    "timestamp": "datetime",
    "any": "any",
    "var": "any"
}

json_common_attributes = {
    "name": {"type": "string", "description": "Name of the object"},
    "epoch": {"type": "integer", "description": "Epoch time of the object creation"},
    "self": {"type": "string", "format": "uri-reference", "description": "URL of the object"},
    "xid": {"type": "string", "format": "xid", "description": "Relative URL of the object"},
    "description": {"type": "string", "description": "Description of the object"},
    "documentation": {"type": "string", "format": "uri-reference", "description": "URI of the documentation of the object"},
    "labels": {"type": "object", "description": "Labels for the object"},
    "createdat": {"type": "string", "format": "date-time", "description": "Time of the object creation"},
    "modifiedat": {"type": "string", "format": "date-time", "description": "Time of the object modification"}
}

avro_common_attributes = [
    {"name": "name", "type": ["string", "null"], "doc": "Name of the object"},
    {"name": "epoch", "type": ["int", "null"], "doc": "Epoch time of the object creation"},
    {"name": "self", "type": "string", "doc": "URL of the object"},
    {"name": "xid", "type": "string", "doc": "XID of the object"},
    {"name": "description", "type": ["string", "null"], "doc": "Description of the object"},
    {"name": "documentation", "type": ["string", "null"], "doc": "URI of the documentation of the object"},
    {"name": "labels", "type": { "type": "map", "values": ["string", "null"]} , "doc": "Labels for the object"},
    {"name": "createdat", "type": [{"type":"int", "logicalType": "time-millis"}, "null"], "doc": "Time of the object creation"},
    {"name": "modifiedat", "type": [{"type":"int", "logicalType": "time-millis"},"null"], "doc": "Time of the object modification"}
]


def pascal(string):
    if not string or len(string) == 0:
        return string
    words = []
    if '_' in string:
        # snake_case
        words = re.split(r'_', string)
    elif '-' in string:
        # dash-case
        words = re.split(r'-', string)
    elif string[0].isupper():
        # PascalCase
        words = re.findall(r'[A-Z][a-z0-9_]*\.?', string)
    else:
        # camelCase
        words = re.findall(r'[a-z]+\.?|[A-Z][a-z0-9_]*\.?', string)
    result = ''.join(word.capitalize() for word in words)
    return result

def camel(string):
    pascalString = pascal(string)
    return pascalString[0:1].lower() + pascalString[1:]


def generate_openapi(model_definition, metadata_operations=False):

    scalar_header_types = {
        "boolean", "decimal", "integer", "uinteger", "string", "timestamp",
        "uri", "uriabsolute", "urirelative", "uritemplate",
        "url", "urlabsolute", "urlrelative", "xid", "xidtype",
    }
    core_header_attributes = {
        "versionid": {"type": "string"},
        **{name: {"type": "string"} for name in (
            "name", "description", "ancestorid", "format", "formatvalidatedreason",
            "compatibilityvalidatedreason"
        )},
        **{name: {"type": "url"} for name in (
            "self", "shortself", "documentation", "icon"
        )},
        "xid": {"type": "xid"},
        "epoch": {"type": "uinteger"},
        "isdefault": {"type": "boolean"},
        "labels": {"type": "map", "item": {"type": "string"}},
        "createdat": {"type": "timestamp"},
        "modifiedat": {"type": "timestamp"},
        "formatvalidated": {"type": "boolean"},
        "compatibilityvalidated": {"type": "boolean"},
    }
    readonly_headers = {
        "documenturl", "detailsurl", "self", "shortself", "xid", "isdefault", "formatvalidated",
        "formatvalidatedreason", "compatibilityvalidated",
        "compatibilityvalidatedreason"
    }

    def header_attributes(attributes):
        collected = dict(attributes)
        for definition in attributes.values():
            for condition in definition.get("ifvalues", {}).values():
                for name, sibling in header_attributes(
                    condition.get("siblingattributes", {})
                ).items():
                    collected.setdefault(name, sibling)
        return collected

    def document_header_fields(resource, level, request=False):
        singular = resource["singular"]
        attributes = {
            singular + "id": {"type": "string"},
            **core_header_attributes,
            **header_attributes(resource.get("attributes", {})),
            singular + "url": {"type": "uri"},
        }
        if resource.get("hasdocument", True):
            # HTTP-only headers that point to the document and to the
            # xRegistry metadata ($details) of the same entity
            attributes["documenturl"] = {"type": "uri"}
            attributes["detailsurl"] = {"type": "url"}
        if level == "resource" and not request:
            attributes["metaurl"] = {"type": "url"}
            attributes["versionsurl"] = {"type": "url"}
            attributes["versionscount"] = {"type": "uinteger"}
        excluded = {"*", "contenttype", singular, singular + "base64", "meta", "versions"}
        fields = {}
        families = []
        for name, definition in attributes.items():
            if name in excluded or (
                request and (name in readonly_headers or definition.get("readonly", False))
            ):
                continue
            kind = definition.get("type")
            if kind in scalar_header_types:
                fields["xRegistry-" + name] = {
                    "description": f"The {name} attribute.",
                    "schema": {"type": "string"},
                }
            elif kind == "map" and definition.get("item", {}).get("type") in scalar_header_types:
                families.append(f"`xRegistry-{name}.<KEYNAME>`")
        return fields, families

    def reference_header_processing(operation, families):
        if families:
            operation["description"] = (
                operation.get("description", "") + "\n\n"
                "See the [xRegistry Core HTTP Header Processing rules]"
                "(https://github.com/xregistry/spec/blob/main/core/http.md"
                "#http-header-processing)."
            )

    def header_component(section, name, definition):
        components = openapi["components"].setdefault(section, {})
        key = name
        suffix = 2
        while key in components and components[key] != definition:
            key = f"{name}-{suffix}"
            suffix += 1
        components[key] = definition
        return {"$ref": f"#/components/{section}/{key}"}

    def metadata_path_template(path_item, resource, version):
        target = "Version" if version else "Resource"

        def without_meta_parameter(parameters):
            return [
                parameter for parameter in parameters
                if parameter.get("name") != "meta"
            ]

        path_item["parameters"] = without_meta_parameter(path_item.get("parameters", []))
        get = path_item["get"]
        get["description"] = f"Retrieves the {target} metadata."
        get["responses"]["200"]["description"] = f"The {target} metadata."

        put = copy.deepcopy(resourceid_template["put"] if version else path_item["put"])
        if version:
            put["operationId"] += "Version"
            put["tags"] = copy.deepcopy(get["tags"])
            put["responses"]["200"] = copy.deepcopy(get["responses"]["200"])
        patch = copy.deepcopy(put)
        patch["operationId"] = "patch" + put["operationId"][3:]
        path_item["put"] = put
        path_item["patch"] = patch
        put["description"] = f"Creates or replaces the {target} metadata."
        patch["description"] = (
            f"Applies a Core metadata PATCH to the {target}. Omit unchanged "
            "attributes; use null to remove or reset an attribute where Core permits."
        )
        if "post" in path_item:
            post = path_item["post"]
            post["description"] = "Creates a Version using the supplied metadata."
            replace_refs(post, "{%-resourceTypeReference-%}",
                         f"#/components/schemas/{resource['singular']}Version")
        for method in ("put", "patch", "post"):
            if method not in path_item:
                continue
            operation = path_item[method]
            operation["parameters"] = without_meta_parameter(operation.get("parameters", []))
            operation["requestBody"] = {
                "required": True,
                "content": {"application/json": {"schema": {"type": "object"}}}
            }
        return path_item

    def document_path_template(template, resource, version=False):
        path_item = copy.deepcopy(template)
        if not resource.get("hasdocument", True):
            return metadata_path_template(path_item, resource, version) if metadata_operations else path_item
        if "get" in path_item:
            path_item["get"]["responses"]["303"] = {
                "description": "Redirect to the URI of the external document.",
                "headers": {
                    "Location": {
                        "description": "The URI of the external document.",
                        "required": True,
                        "schema": {"type": "string", "format": "uri-reference"},
                    },
                },
            }
        for method in ("get", "put", "post"):
            operation = path_item.get(method)
            if operation is None:
                continue
            if method == "put" and "201" in operation["responses"]:
                operation["responses"]["201"]["content"] = {
                    "application/octet-stream": {
                        "schema": {"type": "string", "format": "binary"}
                    },
                    "application/json": {"schema": {}},
                }
            messages = [
                response for status, response in operation["responses"].items()
                if method in ("get", "post") and status.startswith("2")
            ]
            if "requestBody" in operation:
                messages.append(operation["requestBody"])
            for message in messages:
                if "content" in message:
                    message["content"] = {
                        "application/octet-stream": {
                            "schema": {"type": "string", "format": "binary"}
                        },
                        **message["content"]
                    }
        return path_item

    # now recursively find all $ref attributes in the template and replace them with references to the appropriate schema
    def replace_refs(schema_fragment: dict, expression: str, reference: str):
        for k,v in schema_fragment.items():
            if k == "$ref":
                if expression in v:
                    schema_fragment[k] = v.replace(expression, reference)
            if isinstance(v, dict):
                replace_refs(v, expression, reference)
            elif isinstance(v, list):
                for item in v:
                    if isinstance(item, dict):
                        replace_refs(item, expression, reference)

    def replace_ops(schema_fragment: dict, expression: str, reference: str):
        for k,v in schema_fragment.items():
            if k == "operationId":
                if v.find(expression) != -1:
                    schema_fragment[k] = v.replace(expression, reference)
            if isinstance(v, dict):
                replace_ops(v, expression, reference)
            elif isinstance(v, list):
                for item in v:
                    if isinstance(item, dict):
                        replace_ops(item, expression, reference)

    try:
        template_file_name = os.path.join(os.path.dirname(__file__), '..', 'core', 'templates', 'xregistry_openapi_template.json')
        with open(template_file_name, encoding='utf-8') as file:
            openapi = json.load(file)
        json_schema = generate_json_schema(model_definition, True)
        # merge JSON schema with template
        for schema_name, schema in json_schema["components"]["schemas"].items():
            openapi["components"]["schemas"][schema_name] = schema
        # do the fixups

        path = "/"
        root_template = openapi["paths"][path]
        replace_refs(root_template, "{%-documentTypeReference-%}", f"#/components/schemas/document")

        path = "/{%-groupNamePlural-%}"
        path_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            path_template_copy = copy.deepcopy(path_template)
            replace_refs(path_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
            replace_ops(path_template_copy, "{%-groupNamePlural-%}", f"{pascal(group['plural'])}")
            openapi["paths"][f"/{group['plural']}"] = path_template_copy
        openapi["paths"].pop(path)

        path = "/{%-groupNamePlural-%}/{groupid}"
        group_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            group_template_copy = copy.deepcopy(group_template)
            replace_refs(group_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
            replace_ops(group_template_copy, "{%-groupNameSingular-%}", f"{pascal(group['singular'])}")
            openapi["paths"][f"/{group['plural']}/{{groupid}}"] = group_template_copy

        openapi["paths"].pop(path)
        path = "/{%-groupNamePlural-%}/{groupid}/{%-resourceNamePlural-%}"
        resource_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            for _, resource in group.get("resources", {}).items():
                resource = resolve_resource(group, resource)
                resource_template_copy = copy.deepcopy(resource_template)
                replace_refs(resource_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{resource['singular']}")
                replace_refs(resource_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
                replace_ops(resource_template_copy, "{%-resourceNamePlural-%}", f"{pascal(group['singular'])}{pascal(resource['plural'])}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{resource['plural']}"]= resource_template_copy
            for ximportresources_xid in group.get("ximportresources", []):
                xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
                xid_resource_singular = model_definition["groups"][xid_group_plural]["resources"][xid_resource_plural]["singular"]
                xid_group_singular = model_definition["groups"][xid_group_plural]["singular"]
                resource_template_copy = copy.deepcopy(resource_template)
                replace_refs(resource_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{xid_resource_singular}")
                replace_refs(resource_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{xid_group_singular}")
                replace_ops(resource_template_copy, "{%-resourceNamePlural-%}", f"{pascal(group['singular'])}{pascal(xid_resource_plural)}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{xid_resource_plural}"]= resource_template_copy

        openapi["paths"].pop(path)
        path = "/{%-groupNamePlural-%}/{groupid}/{%-resourceNamePlural-%}/{resourceid}/meta"
        meta_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            for _, resource in group.get("resources", {}).items():
                resource = resolve_resource(group, resource)
                meta_template_copy = copy.deepcopy(meta_template)
                replace_refs(meta_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{resource['singular']}")
                replace_refs(meta_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
                replace_ops(meta_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(resource['singular'])}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{resource['plural']}/{{resourceid}}/meta"]= meta_template_copy
            for ximportresources_xid in group.get("ximportresources", []):
                xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
                xid_resource_singular = model_definition["groups"][xid_group_plural]["resources"][xid_resource_plural]["singular"]
                xid_group_singular = model_definition["groups"][xid_group_plural]["singular"]
                meta_template_copy = copy.deepcopy(meta_template)
                replace_refs(meta_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{xid_resource_singular}")
                replace_refs(meta_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{xid_group_singular}")
                replace_ops(meta_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(xid_resource_plural)}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{xid_resource_plural}/{{resourceid}}/meta"]= meta_template_copy

        openapi["paths"].pop(path)
        path = "/{%-groupNamePlural-%}/{groupid}/{%-resourceNamePlural-%}/{resourceid}$details"
        details_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            for _, resource in group.get("resources", {}).items():
                resource = resolve_resource(group, resource)
                if metadata_operations and not resource.get("hasdocument", True):
                    continue
                details_template_copy = copy.deepcopy(details_template)
                replace_refs(details_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{resource['singular']}")
                replace_refs(details_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
                replace_ops(details_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(resource['singular'])}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{resource['plural']}/{{resourceid}}$details"]= details_template_copy
            for ximportresources_xid in group.get("ximportresources", []):
                xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
                source_group = model_definition["groups"][xid_group_plural]
                source_resource = source_group["resources"][xid_resource_plural]
                if metadata_operations and not resolve_resource(source_group, source_resource).get("hasdocument", True):
                    continue
                xid_resource_singular = source_resource["singular"]
                xid_group_singular = model_definition["groups"][xid_group_plural]["singular"]
                details_template_copy = copy.deepcopy(details_template)
                replace_refs(details_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{xid_resource_singular}")
                replace_refs(details_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{xid_group_singular}")
                replace_ops(details_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(xid_resource_plural)}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{xid_resource_plural}/{{resourceid}}$details"]= details_template_copy

        openapi["paths"].pop(path)
        path = "/{%-groupNamePlural-%}/{groupid}/{%-resourceNamePlural-%}/{resourceid}"
        resourceid_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            for _, resource in group.get("resources", {}).items():
                resource = resolve_resource(group, resource)
                resourceid_template_copy = document_path_template(resourceid_template, resource)
                replace_refs(resourceid_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{resource['singular']}")
                replace_refs(resourceid_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
                replace_ops(resourceid_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(resource['singular'])}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{resource['plural']}/{{resourceid}}"]= resourceid_template_copy
            for ximportresources_xid in group.get("ximportresources", []):
                xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
                xid_resource_singular = model_definition["groups"][xid_group_plural]["resources"][xid_resource_plural]["singular"]
                xid_group_singular = model_definition["groups"][xid_group_plural]["singular"]
                source_group = model_definition["groups"][xid_group_plural]
                source_resource = resolve_resource(source_group, source_group["resources"][xid_resource_plural])
                resourceid_template_copy = document_path_template(resourceid_template, source_resource)
                replace_refs(resourceid_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{xid_resource_singular}")
                replace_refs(resourceid_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{xid_group_singular}")
                replace_ops(resourceid_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(xid_resource_plural)}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{xid_resource_plural}/{{resourceid}}"]= resourceid_template_copy

        openapi["paths"].pop(path)
        path = "/{%-groupNamePlural-%}/{groupid}/{%-resourceNamePlural-%}/{resourceid}/versions"
        versions_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            for _, resource in group.get("resources", {}).items():
                resource = resolve_resource(group, resource)
                versions_template_copy = copy.deepcopy(versions_template)
                replace_refs(versions_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{resource['singular']}Version")
                replace_refs(versions_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
                replace_ops(versions_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(resource['singular'])}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{resource['plural']}/{{resourceid}}/versions"]= versions_template_copy
            for ximportresources_xid in group.get("ximportresources", []):
                xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
                xid_resource_singular = model_definition["groups"][xid_group_plural]["resources"][xid_resource_plural]["singular"]
                xid_group_singular = model_definition["groups"][xid_group_plural]["singular"]
                versions_template_copy = copy.deepcopy(versions_template)
                replace_refs(versions_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{xid_resource_singular}Version")
                replace_refs(versions_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{xid_group_singular}")
                replace_ops(versions_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(xid_resource_plural)}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{xid_resource_plural}/{{resourceid}}/versions"]= versions_template_copy

        openapi["paths"].pop(path)
        path = "/{%-groupNamePlural-%}/{groupid}/{%-resourceNamePlural-%}/{resourceid}/versions/{versionid}"
        versionid_template = openapi["paths"][path]
        for _, group in model_definition.get("groups", {}).items():
            for _, resource in group.get("resources", {}).items():
                resource = resolve_resource(group, resource)
                versionid_template_copy = document_path_template(versionid_template, resource, version=True)
                replace_refs(versionid_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{resource['singular']}Version")
                replace_refs(versionid_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{group['singular']}")
                replace_ops(versionid_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(resource['singular'])}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{resource['plural']}/{{resourceid}}/versions/{{versionid}}"]= versionid_template_copy
            for ximportresources_xid in group.get("ximportresources", []):
                xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
                xid_resource_singular = model_definition["groups"][xid_group_plural]["resources"][xid_resource_plural]["singular"]
                xid_group_singular = model_definition["groups"][xid_group_plural]["singular"]
                source_group = model_definition["groups"][xid_group_plural]
                source_resource = resolve_resource(source_group, source_group["resources"][xid_resource_plural])
                versionid_template_copy = document_path_template(versionid_template, source_resource, version=True)
                replace_refs(versionid_template_copy, "{%-resourceTypeReference-%}", f"#/components/schemas/{xid_resource_singular}Version")
                replace_refs(versionid_template_copy, "{%-groupTypeReference-%}", f"#/components/schemas/{xid_group_singular}")
                replace_ops(versionid_template_copy, "{%-resourceNameSingular-%}", f"{pascal(group['singular'])}{pascal(xid_resource_plural)}")
                openapi["paths"][f"/{group['plural']}/{{groupid}}/{xid_resource_plural}/{{resourceid}}/versions/{{versionid}}"]= versionid_template_copy

        openapi["paths"].pop(path)

        for group in model_definition.get("groups", {}).values():
            resources = [
                (group, resource) for resource in group.get("resources", {}).values()
            ]
            for imported in group.get("ximportresources", []):
                source_group, plural = imported.split("/")[1:]
                owner = model_definition["groups"][source_group]
                resources.append((owner, owner["resources"][plural]))
            for owner, definition in resources:
                resource = resolve_resource(owner, definition)
                if metadata_operations and not resource.get("hasdocument", True):
                    continue
                base = f"/{group['plural']}/{{groupid}}/{resource['plural']}/{{resourceid}}"
                for path, level in (
                    (base, "resource"), (base + "/versions/{versionid}", "version")
                ):
                    for method in ("get", "put", "post"):
                        operation = openapi["paths"][path].get(method)
                        if operation is None:
                            continue
                        response_level = "version" if method == "post" else level
                        fields, families = document_header_fields(resource, response_level)
                        reference_header_processing(operation, families)
                        if not (method == "put" and level == "resource"
                                and not resource.get("hasdocument", True)):
                            for status, response in operation["responses"].items():
                                if status.startswith("2") or (method == "get" and status == "303"):
                                    response.setdefault("headers", {}).update({
                                        name: header_component("headers", name, header)
                                        for name, header in fields.items()
                                    })
                        if method in ("put", "post"):
                            request_fields, _ = document_header_fields(resource, "version", True)
                            operation.setdefault("parameters", []).extend(
                                header_component("parameters", name, {
                                    "name": name, "in": "header", "required": False,
                                    **header
                                })
                                for name, header in request_fields.items()
                            )

        registry_entity_schema = openapi["components"]["schemas"]["RegistryEntity"]
        for _, group in model_definition.get("groups", {}).items():
            group_plural = group["plural"]
            group_singular = group["singular"]
            registry_entity_schema["properties"][f"{group_plural}url"] = {
            "type": "string",
            "format": "uri-reference",
            "description": f"The URL for retrieving the {group_plural} (e.g. endpointsurl)."
            }
            registry_entity_schema["properties"][f"{group_plural}count"] = {
            "type": "integer",
            "minimum": 0,
            "description": f"The count of {group_plural} in the registry."
            }
            registry_entity_schema["properties"][group_plural] = {
            "type": "object",
            "description": f"A map of {group_plural} in the registry, keyed by {group_singular} identifier. Present only if inlined.",
            "additionalProperties": {
                "$ref": f"#/components/schemas/{group_singular}"
            },
            "nullable": True
            }

        return openapi
    except:
        print(f"Error opening template file {template_file_name}")
        raise


def generate_json_schema(model_definition, for_openapi=False, schema_id='', constraints=None) -> dict:
    """
    Generate a JSON schema for the given model definition.

    Args:
        model_definition (dict): The model definition to generate the schema for.
        for_openapi (bool, optional): Whether the schema is being generated for OpenAPI. Defaults to False.
        schema_id (str, optional): The URI to use for the schema's $id. Defaults to ''.
        constraints (dict, optional): Additional JSON Schemas keyed by Resource type path.

    Returns:
        dict: The generated JSON schema.
    """

    def handle_item(resource_schema, type, item, enum_values=None):
        if type == "object":
            resource_schema["type"] = "object"
            if "attributes" in item:
                handle_attributes(resource_schema,  item["attributes"])
        elif type == "map":
            resource_schema["type"] = "object"
            if "type" in item:
                if item["type"] == "object":
                    attr_schema = {"type": "object", "description": "", "properties": {}}
                    if "attributes" in item:
                        handle_attributes(attr_schema, item["attributes"])
                else:
                    attr_schema = copy.deepcopy(json_type_mapping[item["type"]])
                if "description" in item:
                    attr_schema["description"] = item["description"]
                if "description" in attr_schema and attr_schema["description"] == "":
                    del attr_schema["description"]
                resource_schema["additionalProperties"] = attr_schema
                if item["type"] == "object" or item["type"] == "map" or item["type"] == "array":
                    if "item" in item:
                        handle_item(resource_schema["additionalProperties"], item["type"], item["item"])
        elif type == "array":
            resource_schema["type"] = "array"
            if "type" in item:
                if item["type"] == "object":
                    attr_schema = {"type": "object", "description": "", "properties": {}}
                    if "attributes" in item:
                        handle_attributes(attr_schema, item["attributes"])
                    else:
                        attr_schema = copy.deepcopy(attr_schema)
                else:
                    attr_schema = copy.deepcopy(json_type_mapping[item["type"]])
                if "description" in item:
                    attr_schema["description"] = item["description"]
                if "description" in attr_schema and attr_schema["description"] == "":
                    del attr_schema["description"]
                # Apply enum constraint to array items if provided
                item_enum = enum_values
                if item_enum is None and item.get("strict", True) is True:
                    item_enum = item.get("enum")
                if item_enum:
                    attr_schema["enum"] = copy.deepcopy(item_enum)
                resource_schema["items"] = attr_schema
                if item["type"] == "object" or item["type"] == "map" or item["type"] == "array":
                    if "item" in item:
                        handle_item(resource_schema["items"], item["type"], item["item"])



    def handle_attributes(resource_schema, attributes):
        """
        This function takes in a resource schema and a dictionary of attributes and their properties.
        It iterates through each attribute and creates a JSON schema for it based on its properties.
        The function also handles nested attributes and conditional attributes using the "ifvalues" property.
        The resulting schema is added to the resource schema.
        """
        for attr_name, attr_props in attributes.items():
            if attr_props["type"] == "object":
                attr_schema = {"type": "object", "description": "", "properties": {}}
                if "attributes" in attr_props:
                    handle_attributes(attr_schema, attr_props["attributes"])
            else:
                attr_schema = copy.deepcopy(json_type_mapping[attr_props["type"]])

            if "description" in attr_props:
                attr_schema["description"] = attr_props["description"]
            if "description" in attr_schema and attr_schema["description"] == "":
                del attr_schema["description"]

            if attr_props["type"] == "object" or attr_props["type"] == "map" or attr_props["type"] == "array":
                if "item" in attr_props:
                    # Pass enum values if this is an array with enum constraint
                    enum_values = attr_props.get("enum") if attr_props["type"] == "array" else None
                    handle_item(attr_schema, attr_props["type"], attr_props["item"], enum_values)

            if "required" in attr_props and attr_props["required"] == True and not "default" in attr_props:
                if "required" not in resource_schema:
                    resource_schema["required"] = []
                resource_schema["required"].append(attr_name)

            if "ifvalues" in attr_props:
                if attr_name == "*":
                    raise Exception("Can't use wild card attribute name with ifvalues")

                if for_openapi:
                    resource_schema["discriminator"] = {
                        "propertyName": attr_name,
                        "mapping": {}
                    }

                if attr_name in resource_schema["properties"]:
                    resource_schema["properties"].pop(attr_name)
                    if "required" in resource_schema and attr_name in resource_schema["required"]:
                        resource_schema["required"].remove(attr_name)

                one_of = []
                for condition_value, condition_props in attr_props["ifvalues"].items():
                    # create an identifier from condition_value, turning all spaces and special characters in to underscore
                    condition_schema_identifier = attr_name + "_" + "".join([c if c.isalnum() else "_" for c in condition_value])
                    # for openapi, add a reference to this schema in the discriminator mapping
                    if for_openapi:
                        resource_schema["discriminator"]["mapping"][condition_value] = f"#/components/schemas/{condition_schema_identifier}"

                    conditional_attr_schema = copy.deepcopy(attr_schema)
                    conditional_attr_schema.update({
                                "enum": [condition_value],
                            })
                    if "siblingattributes" in condition_props:
                        conditional_schema = {
                                    "properties": {
                                        attr_name: conditional_attr_schema
                                    },
                                    "required": [attr_name]
                                }
                        handle_attributes(conditional_schema,  condition_props.get("siblingattributes", {}))
                    else:
                        conditional_attr_schema.update({
                            "default": condition_value
                        })
                        conditional_schema = {
                            "properties": {
                                        attr_name: conditional_attr_schema
                                    },
                        }

                    if for_openapi:
                        resource_schema["discriminator"]["mapping"][condition_value] = f"#/components/schemas/{condition_schema_identifier}"
                        schema_definitions[condition_schema_identifier] = copy.deepcopy(conditional_schema)
                    else:
                        one_of.append(copy.deepcopy(conditional_schema))
                if len(one_of) > 0:
                    one_of.append({
                        "anyOf": [
                            { "not": { "required": [attr_name] } },
                            {
                                "properties": {
                                    attr_name: { "not": { "enum": list(attr_props["ifvalues"].keys()) } }
                                },
                                "required": [attr_name]
                            }
                        ]
                    })
                    if "oneOf" in resource_schema:
                        resource_schema["allOf"] = [{"oneOf" : resource_schema.pop("oneOf")}]
                        resource_schema["allOf"].append({"oneOf": one_of})
                    else:
                        resource_schema["oneOf"] = one_of
            else:
                if attr_name == "*":
                    if attr_props["type"] == "any":
                        continue
                    if "additionalProperties" in resource_schema:
                        resource_schema["additionalProperties"].update(attr_schema)
                    else:
                        resource_schema["additionalProperties"] = copy.deepcopy(attr_schema)
                else:
                    if not "properties" in resource_schema:
                        resource_schema["properties"] = {}
                    resource_schema["properties"][attr_name] = copy.deepcopy(attr_schema)

    ## body of the core function starts here
    constraints = dict(constraints or {})
    schema_group_names = []
    for k in model_definition.get("groups", {}).keys():
        schema_group_names.append(k.lower())

    if for_openapi:
        reference_prefix = "#/components/schemas/"
        schema = {
            "components": {
                "schemas": {
                    "document": {
                        "type": "object",
                        "properties": {},
                    }
                }
            }
        }
        document_properties = schema["components"]["schemas"]["document"]["properties"]
        schema_definitions = schema["components"]["schemas"]
    else:
        reference_prefix = "#/definitions/"
        schema = {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "$id": schema_id if schema_id else "http://xregistry.io/schema/"+"-".join(schema_group_names),
            "properties": {},
            "definitions": {}
        }
        document_properties = schema["properties"]
        schema_definitions = schema["definitions"]


    for key, group in model_definition.get("groups", {}).items():
        if "plural" not in group: group["plural"] = key
        groups_name = group["plural"]
        group_name = group["singular"]
        # Create a namespace folder for this group's definitions
        # For OpenAPI: use flat keys without -schema suffix
        # For JSON Schema: use nested structure with -schema suffix
        if for_openapi:
            group_definition_prefix = f"{reference_prefix}"
        else:
            group_definition_prefix = f"{reference_prefix}{group_name}-schema/"
        groups_schema = {
            "type": "object",
            "additionalProperties": {"$ref": f"{group_definition_prefix}{group_name}"}
        }

        document_properties[groups_name] = groups_schema
        resource_collection_properties = {}

        for rKey, resource in group.get("resources", {}).items():
            if "plural" not in resource: resource["plural"] = rKey
            resource = resolve_resource(group, resource)
            resource_name = resource["singular"]
            props = {}
            props[resource_name+"id"] = {"type": "string", "description": f"ID of the {resource_name} object"}
            props.update(copy.deepcopy(json_common_attributes))

            if resource.get("hasdocument", True):
                props["documenturl"] = {
                    "type": "string",
                    "format": "uri-reference",
                    "description": f"URI of the {resource_name} document, as served by this registry or the linked {resource_name}url"
                }
                resource_schema = {
                    "type": "object",
                    "properties": props,
                    "oneOf": [
                        {
                            "properties": {
                                resource_name : {
                                    "description": f"Embedded {resource_name} object",
                                    "oneOf": [{"type": "object"},{"type": "string"}]
                                }
                            },
                            "required": [resource_name]
                        },
                        {
                            "properties": {
                                resource_name+"base64" : {
                                    "description": f"Embedded {resource_name} object as binary data",
                                    "type": "string",
                                    "format": "base64"
                                }
                            },
                            "required": [resource_name+"base64"]
                        },
                        {
                            "properties": {
                                resource_name+"url" : {
                                    "description": f"Linked {resource_name} object",
                                    "type": "string",
                                    "format": "uri-reference"
                                }
                            },
                            "required": [resource_name+"url"]
                        },
                        {
                            "not": {
                                "anyOf": [
                                    {"required": [resource_name]},
                                    {"required": [resource_name+"base64"]},
                                    {"required": [resource_name+"url"]}
                                ]
                            }
                        }
                    ]
                }
            else:
                resource_schema = {
                    "type": "object",
                    "properties": props
                }

            attributes = resource.get("attributes", {})
            resource_version_schema = copy.deepcopy(resource_schema)
            props = {}
            props["versionid"] = {"type": "string", "description": f"ID of the {resource_name} version"}
            props.update(copy.deepcopy(resource_version_schema["properties"]))
            resource_version_schema["properties"] = props
            handle_attributes(resource_version_schema, attributes)

            resource_schema.pop("oneOf", None)
            resource_attributes = {
                name: {**definition, "required": False}
                for name, definition in attributes.items()
            }
            handle_attributes(resource_schema, resource_attributes)
            resource_schema["properties"].update({
                "versionsurl": {"type": "string", "format": "uri"},
                "versionscount": {"type": "integer"},
                "versions": {
                    "type": "object",
                    "additionalProperties": {
                        "$ref": f"{group_definition_prefix}{resource_name}Version"
                    }
                }
            })

            constraint = constraints.pop(f"/{key}/{rKey}", None)
            if constraint is not None:
                for projection in (resource_schema, resource_version_schema):
                    projection.setdefault("allOf", []).append(constraint)

            # For OpenAPI: flat keys, for JSON Schema: nested structure
            if for_openapi:
                schema_definitions[f"{resource_name}Version"] = resource_version_schema
            else:
                if f"{group_name}-schema" not in schema_definitions:
                    schema_definitions[f"{group_name}-schema"] = {}
                schema_definitions[f"{group_name}-schema"][f"{resource_name}Version"] = resource_version_schema

            # For OpenAPI: flat keys, for JSON Schema: nested structure
            if for_openapi:
                schema_definitions[resource_name] = resource_schema
            else:
                if f"{group_name}-schema" not in schema_definitions:
                    schema_definitions[f"{group_name}-schema"] = {}
                schema_definitions[f"{group_name}-schema"][resource_name] = resource_schema
            resource_collection_properties[resource["plural"]] = {
                    "type": "object",
                    "additionalProperties": {
                        "$ref": f"{group_definition_prefix}{resource_name}",
                    }
                }

        for ximportresources_xid in group.get("ximportresources", []):
            xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
            xid_group_singular = model_definition["groups"][xid_group_plural]["singular"]
            xid_resource_singular = model_definition["groups"][xid_group_plural]["resources"][xid_resource_plural]["singular"]
            # Use the source group's namespace for imported resources
            # For OpenAPI: flat keys, for JSON Schema: nested structure
            if for_openapi:
                xid_group_definition_prefix = f"{reference_prefix}"
            else:
                xid_group_definition_prefix = f"{reference_prefix}{xid_group_singular}-schema/"
            resource_collection_properties[xid_resource_plural] = {
                    "type": "object",
                    "additionalProperties": {
                        "$ref": f"{xid_group_definition_prefix}{xid_resource_singular}",
                    }
                }

        props = {}
        props[group_name+"id"] = {"type": "string", "description": f"ID of the {group_name} object"}
        props.update(copy.deepcopy(json_common_attributes))
        group_schema = {
            "type": "object",
            "properties": props
        }
        attributes = group.get("attributes", {})
        handle_attributes(group_schema, attributes)
        for resource_collection_name, resource_collection_schema in resource_collection_properties.items():
            group_schema["properties"][resource_collection_name] = resource_collection_schema
        # For OpenAPI: flat keys, for JSON Schema: nested structure
        if for_openapi:
            schema_definitions[group_name] = group_schema
        else:
            if f"{group_name}-schema" not in schema_definitions:
                schema_definitions[f"{group_name}-schema"] = {}
            schema_definitions[f"{group_name}-schema"][group_name] = group_schema
    if constraints:
        raise ValueError("No Resource type for JSON Schema constraints: " + ", ".join(constraints))
    return schema



def generate_json_structure(model_definition, schema_id='', schema_name='') -> dict:
    """Generate a native JSON Structure schema for an xRegistry document."""
    definitions = {}

    def identifier(wire_name):
        words = [word for word in re.split(r'[^A-Za-z0-9]+', wire_name) if word]
        logical_name = words[0] + ''.join(
            word[:1].upper() + word[1:] for word in words[1:]
        ) if words else "value"
        if logical_name[0].isdigit():
            logical_name = "value" + logical_name
        return logical_name

    def type_identifier(wire_name):
        logical_name = identifier(wire_name)
        return logical_name[:1].upper() + logical_name[1:]

    def reference(namespace, type_name):
        return {"type": {"$ref": f"#/definitions/{namespace}/{type_name}"}}

    def add_definition(namespace, suggested_name, schema):
        namespace_definitions = definitions.setdefault(namespace, {})
        type_name = type_identifier(suggested_name)
        existing = namespace_definitions.get(type_name)
        if existing is not None and existing != schema:
            raise ValueError(
                f"Conflicting JSON Structure definition: {namespace}/{type_name}"
            )
        if existing is None:
            namespace_definitions[type_name] = schema
        return type_name

    def apply_annotations(schema, definition):
        if definition.get("description"):
            schema["description"] = definition["description"]
        if definition.get("enum") and definition.get("strict", True):
            schema["enum"] = copy.deepcopy(definition["enum"])

    def value_schema(definition, namespace, suggested_name, require_reference=False):
        value_type = definition["type"]
        if value_type == "object":
            schema = object_schema(
                definition.get("attributes", {}), namespace, suggested_name
            )
            apply_annotations(schema, definition)
            if require_reference:
                type_name = add_definition(namespace, suggested_name, schema)
                return reference(namespace, type_name)
            return schema
        if value_type == "map":
            item = definition.get("item", {"type": "any"})
            schema = {
                "type": "map",
                "values": value_schema(item, namespace, suggested_name + "Value", True)
            }
            apply_annotations(schema, definition)
            return schema
        if value_type == "array":
            item = definition.get("item", {"type": "any"})
            schema = {
                "type": "array",
                "items": value_schema(item, namespace, suggested_name + "Item", True)
            }
            if definition.get("enum"):
                schema["items"]["enum"] = copy.deepcopy(definition["enum"])
            apply_annotations(schema, definition)
            return schema
        if value_type not in json_structure_type_mapping:
            raise ValueError(f"Unsupported JSON Structure type: {value_type}")
        schema = {"type": json_structure_type_mapping[value_type]}
        apply_annotations(schema, definition)
        return schema

    def collect_attributes(attributes):
        collected = dict(attributes)
        for definition in attributes.values():
            for condition in definition.get("ifvalues", {}).values():
                for sibling_name, sibling_definition in condition.get(
                    "siblingattributes", {}
                ).items():
                    collected.setdefault(sibling_name, sibling_definition)
        return collected

    def object_schema(attributes, namespace, owner_name):
        properties = {}
        required = []
        used_names = {}
        additional_properties = False
        for wire_name, definition in collect_attributes(attributes).items():
            if wire_name == "*":
                additional_properties = definition["type"] == "any"
                continue
            logical_name = identifier(wire_name)
            if logical_name in used_names and used_names[logical_name] != wire_name:
                raise ValueError(
                    f"JSON Structure name collision: '{wire_name}' and "
                    f"'{used_names[logical_name]}' both map to '{logical_name}'"
                )
            used_names[logical_name] = wire_name
            property_schema = value_schema(
                definition, namespace, owner_name + type_identifier(logical_name)
            )
            if logical_name != wire_name:
                property_schema["altnames"] = {"json": wire_name}
            properties[logical_name] = property_schema
            if definition.get("required") is True and "default" not in definition:
                required.append(logical_name)
        schema = {
            "type": "object",
            "properties": properties,
            "additionalProperties": additional_properties
        }
        if required:
            schema["required"] = required
        return schema

    common_attributes = {
        "name": {"type": "string", "description": "Name of the object"},
        "epoch": {"type": "integer", "description": "Epoch of the object"},
        "self": {"type": "url", "description": "URL of the object"},
        "xid": {"type": "xid", "description": "XID of the object"},
        "description": {"type": "string", "description": "Description of the object"},
        "documentation": {"type": "url", "description": "Documentation URL"},
        "labels": {"type": "map", "item": {"type": "string"}},
        "createdat": {"type": "timestamp", "description": "Creation time"},
        "modifiedat": {"type": "timestamp", "description": "Modification time"}
    }
    root_properties = {}
    group_metadata = {}
    groups = model_definition.get("groups", {})

    for group_key, group in groups.items():
        group_plural = group.get("plural", group_key)
        namespace = type_identifier(group_plural)
        resource_collections = {}
        for resource_key, unresolved_resource in group.get("resources", {}).items():
            resource = resolve_resource(group, unresolved_resource)
            resource_plural = resource.get("plural", resource_key)
            resource_singular = resource["singular"]
            resource_type_name = type_identifier(resource_singular)
            identity_attributes = {
                resource_singular + "id": {
                    "type": "string",
                    "description": f"ID of the {resource_singular} object"
                },
                **common_attributes
            }
            resource_attributes = dict(identity_attributes)
            # Default-Version attributes are optional on Resources: doc-view
            # responses omit them, and cross-reference writes must omit them.
            resource_attributes.update({
                attribute_name: {**definition, "required": False}
                for attribute_name, definition in collect_attributes(
                    resource.get("attributes", {})
                ).items()
            })
            resource_schema = object_schema(
                resource_attributes, namespace, resource_type_name
            )
            meta_schema = object_schema(
                {
                    resource_singular + "id": identity_attributes[resource_singular + "id"],
                    "self": {"type": "url"},
                    "shortself": {"type": "url"},
                    "xid": {"type": "xid"},
                    "xref": {"type": "xid"},
                    "epoch": {"type": "uinteger"},
                    "labels": {"type": "map", "item": {"type": "string"}},
                    "createdat": {"type": "timestamp"},
                    "modifiedat": {"type": "timestamp"},
                    "readonly": {"type": "boolean"},
                    "compatibility": {"type": "string"},
                    "deprecated": {
                        "type": "object",
                        "attributes": {
                            "effective": {"type": "timestamp"},
                            "removal": {"type": "timestamp"},
                            "alternative": {"type": "uri"},
                            "documentation": {"type": "uri"}
                        }
                    },
                    "defaultversionid": {"type": "string"},
                    "defaultversionurl": {"type": "url"},
                    "defaultversionsticky": {"type": "boolean"},
                    **resource.get("metaattributes", {})
                },
                namespace,
                resource_type_name + "Meta"
            )
            resource_schema["properties"].update({
                "meta": meta_schema,
                "metaurl": {"type": "uri"}
            })
            if resource.get("hasdocument", True):
                resource_schema["properties"].update({
                    "documenturl": {
                        "type": "uri",
                        "description": f"URI of the {resource_singular} document, as served by this registry or the linked {resource_singular}url"
                    },
                    resource_singular: {
                        "type": "any",
                        "description": f"Embedded {resource_singular} document"
                    },
                    resource_singular + "base64": {
                        "type": "binary",
                        "description": f"Base64-encoded {resource_singular} document"
                    },
                    resource_singular + "url": {
                        "type": "uri",
                        "description": f"URI of the {resource_singular} document"
                    }
                })
            version_type_name = resource_type_name + "Version"
            version_schema = object_schema(
                {
                    "versionid": {
                        "type": "string",
                        "description": f"ID of the {resource_singular} version"
                    },
                    **identity_attributes,
                    **resource.get("attributes", {})
                },
                namespace,
                version_type_name
            )
            if resource.get("hasdocument", True):
                version_schema["properties"].update({
                    "documenturl": {"type": "uri"},
                    resource_singular: {"type": "any"},
                    resource_singular + "base64": {"type": "binary"},
                    resource_singular + "url": {"type": "uri"}
                })
            add_definition(namespace, version_type_name, version_schema)
            resource_schema["properties"].update({
                "versionsurl": {"type": "uri"},
                "versionscount": {"type": "uint32"},
                "versions": {
                    "type": "map",
                    "values": reference(namespace, version_type_name)
                }
            })
            add_definition(namespace, resource_type_name, resource_schema)
            resource_collections[resource_plural] = {
                "type": "map",
                "values": reference(namespace, resource_type_name)
            }
        group_metadata[group_plural] = {
            "group": group,
            "namespace": namespace,
            "resource_collections": resource_collections
        }

    for group_plural, metadata in group_metadata.items():
        group = metadata["group"]
        namespace = metadata["namespace"]
        group_singular = group["singular"]
        group_type_name = type_identifier(group_singular)
        group_schema = object_schema(
            {
                group_singular + "id": {
                    "type": "string",
                    "description": f"ID of the {group_singular} object"
                },
                **common_attributes,
                **group.get("attributes", {})
            },
            namespace,
            group_type_name
        )
        group_schema["properties"].update(metadata["resource_collections"])
        for resource_xid in group.get("ximportresources", []):
            source_group_plural, source_resource_plural = resource_xid.split("/")[1:]
            source_metadata = group_metadata[source_group_plural]
            source_resource = resolve_resource(
                groups[source_group_plural],
                groups[source_group_plural]["resources"][source_resource_plural]
            )
            source_resource_type = type_identifier(source_resource["singular"])
            group_schema["properties"][source_resource_plural] = {
                "type": "map",
                "values": reference(source_metadata["namespace"], source_resource_type)
            }
        add_definition(namespace, group_type_name, group_schema)
        root_properties[group_plural] = {
            "type": "map",
            "values": reference(namespace, group_type_name)
        }

    return {
        "$schema": "https://json-structure.org/meta/extended/v0/#",
        "$id": schema_id or "https://xregistry.io/schemas/xregistry.struct.json",
        "$uses": ["JSONStructureAlternateNames"],
        "name": type_identifier(schema_name or "xRegistryDocument"),
        "type": "object",
        "properties": root_properties,
        "additionalProperties": False,
        "definitions": definitions
    }


def generate_avro_schema(model_definition, nullable_optionals=False) -> dict:
    """
    Generates an Avro schema based on the given model definition.

    Args:
        model_definition (dict): The model definition to generate the schema from.

    Returns:
        dict: The generated Avro schema.
    """

    # Pre-scan to determine if GenericRecord is needed anywhere
    def needs_generic_record(attributes):
        """Check if any attribute requires GenericRecord type"""
        for attr_name, attr_props in attributes.items():
            if attr_props.get("type") in ["any", "var"] or \
               (attr_name == "*" and attr_props.get("type") == "object"):
                return True
            if (
                attr_props.get("type") == "object"
                and "item" not in attr_props
                and "attributes" not in attr_props
            ):
                return True
            if "attributes" in attr_props:
                if needs_generic_record(attr_props["attributes"]):
                    return True
            if "item" in attr_props:
                if needs_generic_record({"item": attr_props["item"]}):
                    return True
            if "ifvalues" in attr_props:
                for condition_props in attr_props["ifvalues"].values():
                    if "siblingattributes" in condition_props:
                        if needs_generic_record(condition_props["siblingattributes"]):
                            return True
        return False

    # Check if GenericRecord is needed in the entire model
    generic_record_needed = False
    for _, group in model_definition.get("groups", {}).items():
        if "attributes" in group and needs_generic_record(group["attributes"]):
            generic_record_needed = True
            break
        for _, resource in group.get("resources", {}).items():
            resource = resolve_resource(group, resource)
            if "attributes" in resource and needs_generic_record(resource["attributes"]):
                generic_record_needed = True
                break
        if generic_record_needed:
            break

    avro_generic_record_emitted = False
    record_types = set()

    def reference_named_types(schema):
        # The Resource overlay defines these types before the Versions use them.
        if isinstance(schema, list):
            return [reference_named_types(item) for item in schema]
        if isinstance(schema, dict):
            if schema.get("type") in ("record", "enum", "fixed"):
                return f"{schema['namespace']}.{schema['name']}"
            return {key: reference_named_types(value) for key, value in schema.items()}
        return schema

    def handle_item(resource_schema, type, item, name, enum_values=None, namespace="io.xregistry"):
        if type == "object":
            if "attributes" in item:
                item_schema = { "type": "record", "namespace": namespace, "name" : name+"Type", "fields": []}
                handle_attributes(item_schema, item["attributes"], f"{namespace}.{name}")
                resource_schema["type"] = item_schema
            else:
                # Use GenericRecord reference (it's defined at document level if needed)
                resource_schema["type"] = avro_generic_record_qualified_name
        elif type == "map":
            resource_schema["type"] =  { "type": "map", "name": name+"Type","values": "" }
            if "type" in item:
                item_schema = copy.deepcopy(avro_type_mapping[item["type"]])
                if item["type"] == "object":
                    handle_item(item_schema, "object", item, name+"Item", namespace=namespace)
                elif item["type"] == "map" or item["type"] == "array":
                    if "item" in item:
                        handle_item(item_schema, item["type"], item["item"], name+"Item", namespace=namespace)
                resource_schema["type"]["values"] = item_schema["type"]
            else:
                raise Exception("Map item must have a type specified")
        elif type == "array":
            resource_schema["type"] = { "type": "array", "name": name+"ArrayType", "items": "" }
            if "type" in item:
                item_schema = copy.deepcopy(avro_type_mapping[item["type"]])
                if item["type"] == "object":
                    handle_item(item_schema, "object", item, name+"Item", namespace=namespace)
                    resource_schema["type"]["items"] = item_schema["type"]
                elif item["type"] == "map" or item["type"] == "array":
                    if "item" in item:
                        handle_item(item_schema, item["type"], item["item"], name, namespace=namespace)
                        resource_schema["type"]["items"] = item_schema["type"]
                else:
                    # Apply enum constraint to array items if provided
                    item_enum = enum_values
                    if item_enum is None and item.get("strict", True) is True:
                        item_enum = item.get("enum")
                    if item_enum and enum_values is None and (
                        len(set(item_enum)) != len(item_enum)
                        or not all(
                            isinstance(value, str)
                            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value)
                            for value in item_enum
                        )
                    ):
                        item_enum = None
                    if item_enum:
                        item_schema = {
                            "type": "enum",
                            "name": name+"EnumType",
                            "namespace": namespace,
                            "symbols": item_enum
                        }
                    elif item["type"] in ["any", "var"]:
                        item_schema = item_schema["type"]
                    resource_schema["type"]["items"] = item_schema
            else:
                raise Exception("Array item must have a type specified")


    def handle_attributes(resource_schema, attributes, namespace="io.xregistry"):
        nonlocal avro_generic_record_emitted

        def emit(field, definition):
            if nullable_optionals and not definition.get("required", False):
                field_type = field["type"]
                branches = field_type if isinstance(field_type, list) else [field_type]
                field["type"] = ["null", *(branch for branch in branches if branch != "null")]
                field["default"] = None
            for index, existing in enumerate(resource_schema["fields"]):
                if existing["name"] == field["name"]:
                    resource_schema["fields"][index] = field
                    return
            resource_schema["fields"].append(field)

        for attr_name, attr_props in attributes.items():
            pascal_attr_name = pascal(attr_name)
            # attribute schema is based on the type mapping
            if "type" in attr_props:
                attr_schema = copy.deepcopy(avro_type_mapping[attr_props["type"]])
            else:
                # If 'type' is missing, skip this attribute or handle as needed
                continue
            # Only add a "name" field for types that are actual inline record definitions.
            # If attr_schema["type"] is a dict and has "type" == "record", it's an inline record definition.
            # Do not add "name" for simple types or references like "any"/"var".
            if attr_name != "*" and attr_props["type"] not in ["any", "var"]:
                if isinstance(attr_schema.get("type"), dict) and attr_schema["type"].get("type") == "record":
                    attr_schema["name"] = pascal_attr_name+"Type"
                if isinstance(attr_schema.get("type"), dict) or attr_schema.get("type") == "record":
                    attr_schema["name"] = pascal_attr_name+"Type"
                if isinstance(attr_schema.get("type"), dict) or attr_schema.get("type") == "record":
                    attr_schema["name"] = pascal_attr_name+"Type"

            # add the description, if any, as a doc attribute
            if "description" in attr_props:
                attr_schema["doc"] = attr_props["description"]

            if attr_props["type"] == "object" or attr_props["type"] == "map" or attr_props["type"] == "array":
                if "item" in attr_props:
                    # Pass enum values if this is an array with enum constraint
                    enum_values = attr_props.get("enum") if attr_props["type"] == "array" else None
                    handle_item(attr_schema, attr_props["type"], attr_props["item"], pascal_attr_name, enum_values, namespace)
                else:
                    if attr_props["type"] == "object":
                        # Use GenericRecord reference (it's defined at document level if needed)
                        attr_schema["type"] = avro_generic_record_qualified_name
                    else:
                        raise Exception("array or map attribute must have an item specified")

            if "ifvalues" in attr_props:
                if attr_name == "*":
                    raise Exception("Can't use wild card attribute name with ifvalues")

                if pascal_attr_name in resource_schema["fields"]:
                    resource_schema["fields"].pop(pascal_attr_name)

                union = []
                for condition_value, condition_props in attr_props["ifvalues"].items():
                    # create an identifier from condition_value, turning all spaces and special characters in to underscore
                    condition_schema_identifier = pascal_attr_name + pascal("".join([c if c.isalnum() else "_" for c in condition_value]))
                    conditional_schema = {
                                "type": "record",
                                "namespace": namespace,
                                "name": condition_schema_identifier+"Type",
                                "fields": []
                            }
                    handle_attributes(conditional_schema, condition_props.get("siblingattributes", {}), f"{namespace}.{condition_schema_identifier}")
                    union.append(conditional_schema)
                if len(union) > 0:
                    field_schema = {
                            "name": camel(pascal_attr_name),
                             "type":  union
                    }
                    if "description" in attr_props:
                        field_schema["doc"] = attr_props["description"]
                    emit(field_schema, attr_props)
            else:
                if attr_name == "*":
                    values_type = attr_schema["type"]
                    if values_type == "record":
                        values_type_ref = avro_generic_record_qualified_name
                    else:
                        values_type_ref = values_type

                    field_schema = {
                            "name": "Extensions",
                            "type":  {
                               "type": "map",
                               "name": "ExtensionsType",
                               "default": {},
                               "values": values_type_ref
                             }}
                    if "description" in attr_props:
                        field_schema["doc"] = attr_props["description"]
                    emit(field_schema, attr_props)
                else:
                    attr_schema["name"] = camel(pascal_attr_name)
                    emit(attr_schema, attr_props)



    ## body of the core function starts here
    document_type = {
        "type": "record",
        "name": "DocumentType",
        "namespace": "io.xregistry",
        "fields": [],
    }
    document_properties = document_type["fields"]

    # If GenericRecord is needed anywhere in the schema, define it first as a field
    # This ensures it's available for all references throughout the schema
    if generic_record_needed:
        # Create a version with fully qualified names for recursive references
        generic_record_with_namespace = {
            "type": "record",
            "name": avro_generic_record_name,
            "fields": [
                {
                    "name": "object",
                    "type": {
                        "type": "map",
                        "values": [
                            "null",
                            "boolean",
                            "int",
                            "long",
                            "float",
                            "double",
                            "bytes",
                            "string",
                            {
                                "type": "array",
                                "items": [
                                    "null",
                                    "boolean",
                                    "int",
                                    "long",
                                    "float",
                                    "double",
                                    "bytes",
                                    "string",
                                    avro_generic_record_qualified_name
                                ]
                            },
                            avro_generic_record_qualified_name
                        ]
                    }
                }
            ]
        }
        generic_record_field = {
            "name": "genericRecordDefinition",
            "type": {
                "type": "array",
                "items": generic_record_with_namespace
            },
            "default": [],
            "doc": "Internal field to define GenericRecord type for use in extension attributes"
        }
        document_properties.append(generic_record_field)

    for key, group in model_definition.get("groups", {}).items():
        if "plural" not in group: group["plural"] = key
        groups_name = group["plural"]
        group_name = group["singular"]
        # Create a namespace for this group to avoid type name collisions
        group_namespace = f"io.xregistry.{groups_name}"
        resource_collection_fields = []

        for rKey, resource in group.get("resources", {}).items():
            if "plural" not in resource: resource["plural"] = rKey
            resource = resolve_resource(group, resource)
            resource_name = resource["singular"]
            if (group_namespace, resource_name) in record_types:
                resource_collection_fields.append({
                    "name": camel(resource["plural"]),
                    "type" :{
                        "type": "map",
                        "values": f"{group_namespace}.{pascal(resource_name)}Type"
                    }
                    })
            else:
                record_types.add((group_namespace, resource_name))
                props = copy.deepcopy(avro_common_attributes)
                props.insert(0, {"name": resource_name+"id", "type": "string", "description": f"ID of the {resource_name} object"})
                resource_schema = {
                    "type": "record",
                    "name": pascal(resource_name)+"Type",
                    "namespace": group_namespace,
                    "fields": props
                }
                attributes = resource.get("attributes", {})
                version_fields = [
                    {"name": "versionid", "type": "string", "description": f"ID of the {resource_name} version"},
                    {"name": "ancestorid", "type": "string"},
                    {"name": "isdefault", "type": "boolean"},
                    {"name": "contenttype", "type": ["null", "string"], "default": None}
                ]
                resource_version_schema = copy.deepcopy(resource_schema)
                resource_version_schema["fields"].extend(copy.deepcopy(version_fields))
                resource_version_schema["name"] = pascal(resource_name)+"VersionType"
                overlay = {"fields": copy.deepcopy(version_fields)}
                handle_attributes(overlay, attributes, f"{group_namespace}.{resource['plural']}")
                for field in overlay["fields"]:
                    version_field = copy.deepcopy(field)
                    version_field["type"] = reference_named_types(version_field["type"])
                    for index, existing in enumerate(resource_version_schema["fields"]):
                        if existing["name"] == version_field["name"]:
                            resource_version_schema["fields"][index] = version_field
                            break
                    else:
                        resource_version_schema["fields"].append(version_field)
                    branches = field["type"] if isinstance(field["type"], list) else [field["type"]]
                    field["type"] = ["null", *[branch for branch in branches if branch != "null"]]
                    field["default"] = None
                    for index, existing in enumerate(resource_schema["fields"]):
                        if existing["name"] == field["name"]:
                            resource_schema["fields"][index] = field
                            break
                    else:
                        resource_schema["fields"].append(field)
                resource_schema["fields"].extend([
                    {
                        "name": "versions",
                        "type": ["null", {"type": "map", "values": resource_version_schema}],
                        "default": None
                    },
                    {"name": "versionsurl", "type": ["null", "string"], "default": None},
                    {"name": "versionscount", "type": ["null", "long"], "default": None}
                ])

                resource_collection_fields.append({
                    "name": camel(resource["plural"]),
                    "type" :{
                        "type": "map",
                        "values": resource_schema
                    }
                })

        for ximportresources_xid in group.get("ximportresources", []):
            xid_group_plural, xid_resource_plural = ximportresources_xid.split("/")[1:]
            xid_resource_singular = model_definition["groups"][xid_group_plural]["resources"][xid_resource_plural]["singular"]
            # Use the source group's namespace for imported resources
            xid_group_namespace = f"io.xregistry.{xid_group_plural}"
            resource_collection_fields.append({
                    "name": camel(xid_resource_plural),
                    "type" :{
                        "type": "map",
                        "values": f"{xid_group_namespace}.{pascal(xid_resource_singular)}Type"
                    }
                    })
        props = copy.deepcopy(avro_common_attributes)
        props.insert(0, {"name" : group_name+"id", "type": "string", "description": f"ID of the {group_name} object"})
        group_schema = {
            "type": "record",
            "name": pascal(group_name)+"Type",
            "namespace": group_namespace,
            "fields": props,
        }
        attributes = group.get("attributes", {})
        handle_attributes(group_schema, attributes, group_namespace)
        for resource_collection in resource_collection_fields:
            group_schema["fields"].append(resource_collection)
        groups_schema = {
            "name": camel(groups_name),
            "type": {
                "type": "map",
                "values": group_schema
            }
        }
        document_properties.append(groups_schema)

    return document_type


def resolve_resource(group, resource):
    if "uri" in resource:
        try:
            base_uri = group["$source"]
            file_uri = resource["uri"]

                    # split off the JSON pointer part, if any
            if "#" in file_uri:
                file_uri, json_pointer = file_uri.split("#", 1)
                    # find out if it is a http URL or a relative path
            if file_uri.lower().startswith('http'):
                        # it is a http URL, retrieve the file
                import requests
                response = requests.get(file_uri)
                resource_object = response.json()
            else:
                file_uri = file_uri.replace('/', os.sep)
                path = os.path.join(os.path.dirname(base_uri), file_uri)
                        # it is a file path, load the file
                with open(path, encoding='utf-8') as file:
                    resource_object = json.load(file)
            if json_pointer:
                resource = resolve_pointer(resource_object, json_pointer)
            else:
                resource = resource_object
        except:
            print(f"Error loading model definition from {file_uri}")
            raise
    return resource





# Replace this with your model definition
model_definition = {
    "schemas": ["json-schema/draft-07"],
    #... rest of your model definition
}


def resolve_imports(basedir, node):
    """
    recursively resolve all $includes in the model definition.
    This code handles two cases. The legacy case where the $include is
    relative file path (URL)
    """

    if isinstance(node, dict):
        if "$include" in node:
            obj_ref = ''
            file_ref = node["$include"]
            # strip # anchor portion from the file reference
            if "#" in file_ref:
                fr = file_ref.split("#")
                file_ref = fr[0]
                obj_ref = fr[1]
            file_ref = file_ref.replace('/', os.sep)
            import_file = os.path.join(basedir, file_ref)
            with open(import_file, encoding='utf-8') as file:
                import_definition = json.load(file)
            del node["$include"]
            if obj_ref:
                node.update(resolve_pointer(import_definition, obj_ref))
            else:
                node.update(import_definition)
        for k,v in node.items():
            node[k] = resolve_imports(basedir, v)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            node[i] = resolve_imports(basedir, item)
    return node


# read model definition from file ../schema/model.json
# make the path relative to this script file, irrespective of working directory

def main():
    parser = argparse.ArgumentParser(description='Generate JSON schema from model definition')
    parser.add_argument('--type', type=str, help='type of document to generate', choices=['json-schema', 'json-structure', 'avro-schema', 'openapi'], default='json-schema')
    parser.add_argument('--output', type=str, help='Path for output file', default='', required=False)
    parser.add_argument('--schema-id', type=str, help='URI for the $id field in the schema', default='', required=False)
    parser.add_argument('--schema-name', type=str, help='Root type name for JSON Structure output', default='', required=False)
    parser.add_argument('--json-schema-constraints', help='JSON file mapping Resource type paths to additional JSON Schemas')
    parser.add_argument('--avro-nullable-optionals', action='store_true', help='Encode absent optional model attributes as Avro nulls')
    parser.add_argument('--openapi-metadata-operations', action='store_true', help='Generate metadata-only operations for Resources with no document')
    parser.add_argument('input_files', type=str, help='Path to input files', nargs='+')

    args = parser.parse_args()
    for option, value, schema_type in (
        ("--json-schema-constraints", args.json_schema_constraints, "json-schema"),
        ("--avro-nullable-optionals", args.avro_nullable_optionals, "avro-schema"),
        ("--openapi-metadata-operations", args.openapi_metadata_operations, "openapi"),
    ):
        if value and args.type != schema_type:
            parser.error(f"{option} requires --type {schema_type}")

    constraints = None
    if args.json_schema_constraints:
        with open(args.json_schema_constraints, encoding='utf-8') as file:
            constraints = json.load(file)
        if not isinstance(constraints, dict) or not all(isinstance(value, dict) for value in constraints.values()):
            parser.error("--json-schema-constraints expects an object mapping Resource type paths to schema objects")

    json_schema = None
    model_definition = { "groups": {} }
    for input_file in args.input_files:
        with open(input_file, encoding='utf-8') as file:
            print(f"> {input_file} as '{args.type}'")
            input_definition = json.load(file)
            input_definition = resolve_imports(os.path.dirname(input_file), input_definition)
            if "groups" in input_definition:
                for group_name, group_definition in input_definition["groups"].items():
                    # convert file.name to using OS separators
                    file_name = file.name.replace('/', os.sep)
                    group_definition["$source"] = os.path.join(os.getcwd(),file_name)
                    if group_name not in model_definition["groups"]:
                        model_definition["groups"][group_name] = group_definition
    if (args.type == 'json-schema'):
        json_schema = generate_json_schema(model_definition, schema_id=args.schema_id, constraints=constraints)
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as of:
                json.dump(json_schema, of, indent=2)
        else:
            print(json.dumps(json_schema, indent=2))
    elif (args.type == 'json-structure'):
        json_structure = generate_json_structure(
            model_definition,
            schema_id=args.schema_id,
            schema_name=args.schema_name
        )
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as of:
                json.dump(json_structure, of, indent=2)
        else:
            print(json.dumps(json_structure, indent=2))
    elif (args.type == 'avro-schema'):
        avro_schema = generate_avro_schema(model_definition, nullable_optionals=args.avro_nullable_optionals)
        if args.output:
            with open(args.output, 'w') as of:
                json.dump(avro_schema, of, indent=2)
        else:
            print(json.dumps(avro_schema, indent=2))
    elif (args.type == 'openapi'):
        openapi = generate_openapi(model_definition, metadata_operations=args.openapi_metadata_operations)
        if args.output:
            with open(args.output, 'w') as of:
                json.dump(openapi, of, indent=2)
        else:
            print(json.dumps(openapi, indent=2))


if __name__ == '__main__':
    main()
