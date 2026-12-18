# xRegistry Events

<!-- words: eventreceiver xregtxid txid -->

## Abstract

This specification defines the events that an xRegistry server MAY generate.

## Table of Contents

- [Overview](#overview)
- [Notations and Terminology](#notations-and-terminology)
  - [Notational Conventions](#notational-conventions)
- [Event Definition](#event-definition)
- [Entity Events](#entity-events)
- [Cross-Referenced Resource Events](#cross-referenced-resource-events)
- [Sample xRegistry Interactions](#sample-xregistry-interactions)

## Overview

As updates are made to entities within an xRegistry server, events SHOULD
be generated to notify interested parties of those changes. The events defined
by this specification are defined as CloudEvents and implementations MUST
generate events that are compliant with the
[CloudEvents specification](https://cloudevents.io).

This specification does not mandate the mechanisms by which events are sent
to consumers, nor does it mandate how consumers register interest in receiving
events.

Below is a sample event payload (the CloudEvents `data` context attribute)
serialized in JSON:

```yaml
{
  "action": "io.xregistry.group.updated",
  "registry": "https://example.com",
  "xid": "/dirs/d1",
  "time": "2025-09-01T12:01:02Z",
  "txid": "B9282-129301",
  "epoch": 5
}
```

When serialized as a "binary" CloudEvent, over HTTP, it would look like:

```yaml
POST /eventReceiver HTTP/1.1
Host: ...
ce-specversion: 1.0
ce-type: io.xregistry.group.updated
ce-source: https://example.com
ce-subject: /dirs/d1
ce-id: A234-1234-1234
ce-time: 2025-09-01T12:01:02Z
ce-xregtxid: B9282-129301
Content-Type: application/json; charset=utf-8
Content-Length: ...

{
  "action": "io.xregistry.group.updated",
  "registry": "https://example.com",
  "xid": "/dirs/d1",
  "time": "2025-09-01T12:01:02Z",
  "txid": "B9282-129301",
  "epoch": 5
}
```

and when serialized as a "structured" CloudEvent, it would look like:

```yaml
{
  "specversion": "1.0",
  "type": "io.xregistry.group.updated",
  "source": "https://example.com",
  "subject": "/dirs/d1",
  "id": "A234-1234-1234",
  "time": "2025-09-01T12:01:02Z",
  "xregtxid": "B9282-129301",

  "data": {
    "action": "io.xregistry.group.updated",
    "registry": "https://example.com",
    "xid": "/dirs/d1",
    "time": "2025-09-01T12:01:02Z",
    "txid": "B9282-129301",
    "epoch": 5
  }
}
```

## Notations and Terminology

### Notational Conventions

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be
interpreted as described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

In the pseudo JSON format snippets `?` means the preceding item is OPTIONAL,
`*` means the preceding item MAY appear zero or more times, and `+` means the
preceding item MUST appear at least once. The presence of the `#` character
means the remaining portion of the line is a comment. Whitespace characters in
the JSON snippets are used for readability and are not normative.

Use of the `<...>` notation indicates a substitutable value that is
meant to be replaced with a runtime situation-specific value as defined by
the word/phrase in the angled brackets. For example `<NAME>` might be expected
to be replaced by the "name" of the item being discussed.

## Event Definition

Notification of changes to the entities within an xRegistry server SHOULD be
exposed as events. These changes could be the result of an end-user interaction
with the Registry, or due to some other (possibly internal) processing of
the Registry data.

If an entity is created in an interaction, and then modified due to some other
processing within the same interaction, a single `created` event MUST be
generated for that entity, not an additional `updated` event. This does not
suppress a `deprecated` event for that entity when its trigger is met. For
example, creating a Resource with multiple Versions via a single `PUT` yields
a Resource `created` event, not a Resource `updated` event for each Version.

For example, creating a Group with `deprecated` set generates Group
`created` and `deprecated` events. Creating a Resource with `meta.deprecated`
set generates Resource `created` and `deprecated` events. Neither generates
an `updated` event for the newly created entity. Changing deprecation on an
existing Group or Resource generates `updated` and `deprecated` events for
that entity. Events for other entities in those interactions are unchanged.

If a successful write creates a Version and then prunes it in the same
interaction to enforce
[`maxversions`](model.md#groupsstringresourcesstringmaxversions), the server
MUST generate both a `created` and a `deleted` event for that Version, not
an `updated` event for changes made to it before pruning.

The following sections specify the payload attributes defined for xRegistry
events. Implementations MAY define additional attributes.

Notes about the use of CloudEvents:
- Not all CloudEvents context attributes are fully described in this
  specification. Implementations MUST adhere to the
  [CloudEvents](https://cloudevents.io) specification.
- For CloudEvents context attributes that are not explicitly defined (such as
  `id`), unless otherwise stated, implementations are free to choose an
  appropriate value.
- Some xRegistry event attributes will appear to be duplicated in the
  CloudEvents context attributes. This is to allow for middleware to examine
  these fields without the need to examine the event payload - one of the
  main benefits of CloudEvents.

### `action`

This REQUIRED attribute's value MUST be a string indicating the action taken
on the entity in question.

The value MUST be of the form:
    `io.xregistry.<ENTITY>.<ACTION>`

where:
- `<ENTITY>` is the type of xRegistry entity that was acted upon. It MUST be
  one of:
  - `registry`
  - `model`
  - `modelsource`
  - `capabilities`
  - `group`
  - `resource`
  - `version`

- `<ACTION>` is the operation performed on the entity. It MUST be one of:
  - `created`
  - `updated`
  - `deprecated`
  - `deleted`

  Not all `<ACTION>` values are applicable to all entities. See the
  [Entity Events](#entity-events) section for more information.

This value MUST also appear as the CloudEvents
[`type`](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md#type)
content attribute.

Example:
- `"action": "io.xregistry.resource.updated"`

### `registry`

This REQUIRED attribute MUST be an absolute URL to the root of the xRegistry
in which the entity exists.

Due to environmental/deployment choices, a single instance of an xRegistry
server might not always be accessible via the same URL by all clients. As
such, the value of this attribute for each event sent to each event consumer
SHOULD be correlated to the URL of the authority (i.e. Registry root) as seen
by the client that established the interest in receiving events. In other
words, in a simple pub/sub model, when a "subscription" is created a reference
to an xRegistry instance will be associated with that request; the Registry
root of that reference would be the event's `registry` attribute for all
events published for that subscription.

This value MUST also appear as the CloudEvents
[`source`](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md#source-1)
context attribute.

Example:
- `"registry": "https://registry.example.com"`

### `xid`

This REQUIRED attribute MUST be the path to the data/entity. In most cases
this will be an entity's XID, but if the data does not have an XID associated
with it (e.g. `/modelsource`), then it is the relative path from the root
of the registry to that data. This value MUST start with a leading `/`.

This value MUST also appear as the CloudEvents
[`subject`](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md#subject)
context attribute. While `subject` is OPTIONAL in the CloudEvents specification,
it is REQUIRED to be present in an xRegistry event.

Note: constructing a URL by appending the `xid`/`subject` value to the
`registry`/`source` value MUST result in an absolute URL to the entity
(assuming any trailing `/` on `registry` is removed since XIDs always start
with `/`).

Example:
- `"xid": "/dirs/d1/files/f1"`

### `time`

This OPTIONAL, but RECOMMENDED, attribute is the time when the interaction
occurred.
- This value MUST be the same for all events generated within the same
  [txid](#txid).
- MUST use the same timestamp format as specified in the xRegistry
  specification for [`modifiedat`](spec.md#modifiedat-attribute).
- MUST match the timestamp associated with the xRegistry interaction.
  This would be the same value that will be used for each modified entity's
  [`modifiedat`](spec.md#modifiedat-attribute) attribute - assuming the client
  didn't specify an explicit value to override it.

The CloudEvents
[`time`](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md#time)
context attribute is OPTIONAL but RECOMMENDED. Its value MAY differ from the
payload's `time` attribute if the CloudEvents processor is separate from the
original event's processing.

Example:
- `"time": "2025-09-01T12:01:02Z"`

### `txid`

This OPTIONAL, but RECOMMENDED, attribute is the [xRegistry Transaction
ID](spec.md#xregistry-transaction-id) value. A value that uniquely
identifies the interaction in which one or more events occurred.

Example:
- `"txid": "B9282-129301"`

This value, if defined, MUST appear as a CloudEvents extension attribute
named `xregtxid`. For example:

```yaml
ce-xregtxid: B9282-129301
```

as an HTTP header in CloudEvents binary mode, or:

```yaml
"xregtxid": "B9282-129301"
```

as a JSON attribute in CloudEvents structured mode.

### `epoch`

This attribute is the entity's `epoch` value as seen at the end of the
interaction, or just before pruning for a Version that was created and
pruned in the same interaction. This MUST be included in `created` and
`updated` events for Registries, Groups, Resources and Versions. It MUST NOT
be present in `deleted` events. For all other entities or events, this
attribute MUST NOT appear.

Example:
- `"epoch": 12`

### `meta.epoch`

When a Resource (not a Version) or a Resource's "meta" sub-object is the
entity in question, this attribute MUST be present and its value MUST be the
Resource's `meta.epoch` value as seen at the end of the interaction.

It MUST appear for `created` and `updated` Resource events. It MUST NOT
be included for Resource `deleted` events.

Note that Resource `created` and `updated` events will include both `epoch`
and `meta.epoch` attributes even if one of them didn't change for the
interaction.

Example:
- `"meta.epoch": 5`

## Event Serialization

The complete payload of the event MUST be serialized as:

```yaml
{
  "action": "<STRING>",
  "registry": "<URL>",
  "xid": "<XID>",
  "time": "<TIMESTAMP>", ?
  "txid": "<STRING>", ?
  "epoch": UINTEGER, ?
  "meta.epoch": UINTEGER ?
}
```

A JSON Schema for this payload is available in [events.json](events.json).

## Entity Events

This section defines which `<ACTION>` values are applicable for each `<ENTITY>`
value.

### `registry` Events

- Action: `created`
  - STRONGLY RECOMMENDED to be generated when a new Registry is created.
    This event isn't mandated since the action of creating a new Registry
    is not defined in the xRegistry specification, and therefore (technically)
    out of scope. However, for interoperability, the suggested event is defined
    here.

  - If, during the process of creating a new Registry, the model, modelsource
    or entities are modified/created, then events for those actions MUST be
    generated as well.

- Action: `updated`
  - MUST be generated when a Registry's attribute is updated.

  - MUST be generated when a Group is created or deleted. To see which
    specific Groups were impacted, the `io.xregistry.group.created` and
    `io.xregistry.group.deleted` events would need to be examined.

  - MUST be generated when `model`, `modelsource` or `capabilities` are
    updated.

- Action: `deleted`
  - STRONGLY RECOMMENDED to be generated when a Registry is deleted.
    This event isn't mandated since the action of deleting a new Registry
    is not defined in the xRegistry specification, and therefore (technically)
    out of scope. However, for interoperability, the suggested event is defined
    here.

  - It is STRONGLY RECOMMENDED that a `deleted` event be generated for each
    entity within the deleted Registry. The optionality of this requirement
    is to allow for situations where implementations (or users) might view
    such a large volume of events to be problematic in their use cases.

### `model` Events

- Action: `updated`
  - MUST be generated when the Registry's model is updated. This might occur
    due to a user action (e.g. updating `modelsource`) or an internal (system)
    action.

  - An `io.xregistry.registry.updated` event MUST also be generated.

Often `io.xregistry.model.updated` and `io.xregistry.modelsource.updated`
will be generated at the same time since model updates are most likely done
by changing the `modelsource` attribute. However, since the `model` might
change for other reasons, users who are interested in all `model` changes need
to watch for `io.xregistry.model.updated` events, not
`io.xregistry.modelsource.updated` events.

### `modelsource` Events

- Action: `updated`
  - MUST be generated when the Registry's `modelsource` attribute is updated.

  - An `io.xregistry.registry.updated` event MUST also be generated.

Often `io.xregistry.model.updated` and `io.xregistry.modelsource.updated`
will be generated at the same time since model updates are most likely done
by changing the `modelsource` attribute. However, since the `model` might
change for other reasons, users who are only interested in changes related
to user modifications of the model need to watch for
`io.xregistry.modelsource.updated` events, not `io.xregistry.model.updated`
events.

### `capabilities` Events

- Action: `updated`
  - MUST be generated when a Registry's capabilities are updated.

  - An `io.xregistry.registry.updated` event MUST also be generated.

### `group` Events

- Action: `created`
  - MUST be generated when a new Group is created.

  - An `io.xregistry.registry.updated` event MUST also be generated.

- Action: `updated`
  - MUST be generated when a Group's attribute is updated.

  - MUST be generated when a Resource is created or deleted. To see which
    specific Resources were impacted, the `io.xregistry.resource.created` and
    `io.xregistry.resource.deleted` events would need to be examined.

  - MUST also be generated when the `deprecated` sub-object of an existing
    Group is changed.

- Action: `deprecated`
  - MUST be generated when a Group's `deprecated` sub-object is set, deleted or
    any of its attributes are updated. Note, deleting the `deprecated`
    sub-object in a production environment is discouraged.

  - If the Group is not created in the same interaction, an
    `io.xregistry.group.updated` event MUST also be generated.

- Action: `deleted`
  - MUST be generated when a Group is deleted.

  - An `io.xregistry.registry.updated` event MUST also be generated.

### `resource` Events

- Action: `created`
  - MUST be generated when a new Resource is created.

  - At least one `io.xregistry.version.created` event MUST also be
    generated since at least one Version MUST also be created.

  - An `io.xregistry.group.updated` event MUST also be generated.

- Action: `updated`
  - MUST be generated when:
    - A Resource's attribute (from the default Version entity) is updated.
      Note that a `io.xregistry.version.updated` event MUST also be generated.

    - A Version is created or deleted.

      While the `versions` attribute is present due to the child collection
      changing, in order to see which specific Versions were impacted, the
      `io.xregistry.version.created` and `io.xregistry.version.deleted` events
      would need to be examined.

    - A Resource's `meta` sub-object is update.

      For an existing Resource, this includes changes to the `deprecated`
      sub-object.

      Note that a `io.xregistry.version.updated` event MUST NOT be generated
      for either the prior or new default Version due to the default Version
      changing despite their `isdefault` attributes changing. See the
      [Attributes "read-only" clarification text](spec.md#read-only-changed)
      for more information. In general, an `updated` event will be generated
      for an entity when its `epoch` attribute is changed during an interaction.

  - When a Resource's domain-specific document that is stored within the
    Registry is modified, then the Resource's `SINGULAR` attribute MUST be
    included in `changed`, not `SINGULARbase64` - even if the `base64` variant
    is used during serialization of the Resource.

- Action: `deprecated`
  - MUST be generated when a Resource's `meta.deprecated` sub-object is set,
    deleted, or when any of its attributes are updated. Note, deleting the
    `meta.deprecated` sub-object in a production environment is discouraged.

  - If the Resource is not created in the same interaction, an
    `io.xregistry.resource.updated` event MUST also be generated.

- Action: `deleted`
  - MUST be generated when a Resource is deleted.

  - A `io.xregistry.version.deleted` event MUST also be generated for each
    Version.

  - An `io.xregistry.group.updated` event MUST also be generated.

### `version` Events

- Action: `created`
  - MUST be generated when a new Version is created.

  - An `io.xregistry.resource.updated` event MUST also be generated.

- Action: `updated`
  - MUST be generated when a Version attribute is updated. Note that a
    `io.xregistry.resource.updated` event MUST also be generated if this
    Version is also the Resource's default Version.

- Action: `deleted`
  - MUST be generated when a Version is deleted.

  - An `io.xregistry.resource.updated` event MUST also be generated.

## Cross-Referenced Resource Events

Resources that use the
[Cross Referencing Resources](spec.md#cross-referencing-resources) feature
(i.e. are "source" Resources that "target" another Resource via the `meta.xref`
attribute), MUST appear (to clients) to follow the same rules as
non-cross-references Resources. This means:

- When a Resource is converted from a normal Resource into a cross-reference
  Resource:
  - A `resource.updated` event MUST be generated for the source Resource.
  - A `version.created` event MUST be generated for any `versionid` that
    exists in the target Resource but not in the source Resource.
  - A `version.deleted` event MUST be generated for any `versionid` that is in
    the original source Resource but not in the target Resource.
  - A `version.updated` MUST be generated for any `versionid` that is present
    in both.
  - If the target Resource is deprecated then a `resource.deprecated` event
    MUST be generated, even if the original source Resource was already
    deprecated.

- When a Resource is converted from a cross-reference Resource into a
  normal Resource then similar logic applies:
  - A `resource.updated` event MUST be generated for the source Resource.
  - A `version.created` event MUST be generated for any `versionid` that
    exists in the source Resource but not in the target Resource.
  - A `version.deleted` event MUST be generated for any `versionid` that is in
    the target Resource but not in the source Resource.
  - A `version.updated` MUST be generated for any `versionid` that is present
    in both.

- Actions taken on a target Resource MUST result in similar events being
  generated for all source Resources that reference that target Resource.
  This include Version creation/deletion/modifications as well as
  Resource/Meta modifications. However, in the case of the target Resource
  itself being deleted, the source Resource is not deleted; instead a
  `resource.updated` event is generated and it becomes a "dangling"
  cross-reference.

## Sample xRegistry Interactions

This section shows some xRegistry interactions and the related event data that
is generated. For brevity, the text focuses just on the most important
attributes, excluding the ones that are not very interesting (e.g. `time`)
from an educational perspective.

In these examples, unless otherwise stated, assume that the Registry has
the following model definition:

```yaml
{
  "groups": {
    "dirs": {
      "singular": "dir",
      "resources": {
        "files": {
          "singular": "file"
        }
      }
    }
  }
}
```

### Update a Registry attribute

- Interaction:
  - `PATCH /`
  - Body: `{ "name": "foo" }`
- Events:
  - `io.xregistry.registry.updated`
    - `xid`: `/`
    - `epoch`: Registry's `epoch` value

### Create a tree of entities

- Empty Registry
- Interaction:
  - `PUT /dirs/d1/files/f1/versions/v1$details`
  - Body: `{}`
- Events:
  - `io.xregistry.registry.updated`
    - `xid`: `/`
    - `epoch`: Registry's `epoch` value
  - `io.xregistry.group.created`
    - `xid`: `/dirs/d1`
    - `epoch`: Group's `epoch` value
  - `io.xregistry.resource.created`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value
    - `meta.epoch`: Resource's `meta.epoch` value
  - `io.xregistry.version.created`
    - `xid`: `/dirs/d1/files/f1/versions/v1`
    - `epoch`: Version's `epoch` value

### Update a Resource attribute (a default Version attribute)

- Current default Version is `v1`
- Interaction:
  - `PATCH /dirs/d1/files/f1$details`
  - Body: `{ "name": "foo" }`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (`v1`'s `epoch`)
    - `meta.epoch`: Resource's `meta.epoch` value (unchanged)
  - `io.xregistry.version.updated`
    - `xid`: `/dirs/d1/files/f1/versions/v1`
    - `epoch`: Version's `epoch` value

### Update a Resource's meta sub-object

- Interaction:
  - `PATCH /dirs/d1/files/f1/meta`
  - Body: `{ "compatibility": "backward" }`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's - unchanged)
    - `meta.epoch`: Resource's `meta.epoch` value

### Update a Resource's meta sub-object and deprecate the Resource

- Interaction:
  - `PATCH /dirs/d1/files/f1/meta`
  - Body: `{ "compatibility": "backward", "deprecated": {...} }`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's - unchanged)
    - `meta.epoch`: Resource's `meta.epoch` value
      `meta.deprecated`
  - `io.xregistry.resource.deprecated`
    - `xid`: `/dirs/d1/files/f1`

### Import an entire Registry

- Empty Registry
- Interaction:
  - `PUT /`
  - Body: Registry attributes, `modelsource`, `capabilities`, Groups,
    Resources, Versions
- Events:
  - `io.xregistry.registry.updated`
    - `xid`: `/`
    - `epoch`: Registry's `epoch` value
  - `io.xregistry.model.updated`
    - `xid`: `/model`
  - `io.xregistry.modelsource.updated`
    - `xid`: `/modelsource`
  - `io.xregistry.capabilities.updated`
    - `xid`: `/capabilities`
  - `io.xregistry.group.created` for each new Group
    - `xid`: `/dirs/d1`
    - `epoch`: Group's `epoch` value
  - `io.xregistry.resource.created` for each new Resource
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's)
    - `meta.epoch`: Resource's `meta.epoch` value
  - `io.xregistry.version.created` for each new Version
    - `xid`: `/dirs/d1/files/f1/versions/v1`
    - `epoch`: Version's `epoch` value

### Create a new Version - non-sticky

- Current default Version (v1) is not "sticky"
- Interaction:
  - `PUT /dirs/d1/files/f1/versions/v2$details`
  - Body: `{}`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's)
    - `meta.epoch`: Resource's `meta.epoch` value
  - `io.xregistry.version.created`
    - `xid`: `/dirs/d1/files/f1/versions/v2`
    - `epoch`: Version's `epoch` value

### Create a new Version directly - sticky

- Current default Version (v1) is "sticky"
- Interaction:
  - `PUT /dirs/d1/files/f1/versions/v2$details`
  - Body: `{}`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's)
    - `meta.epoch`: Resource's `meta.epoch` value
  - `io.xregistry.version.created`
    - `xid`: `/dirs/d1/files/f1/versions/v2`
    - `epoch`: Version's `epoch` value

### Change `defaultversionid` pointer

- Current default Version is `v1`
- Interaction:
  - `PATCH /dirs/d1/files/f1/meta`
  - Body: `{ "defaultversionid": "v2" }`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's)
    - `meta.epoch`: Resource's `meta.epoch` value

  Note that no `io.xregistry.version.updated` event is generated.

### Update a Version attribute (the default Version)

- Current default Version is `v1`
- Interaction:
  - `PATCH /dirs/d1/files/f1/versions/v1$details`
  - Body: `{ "name": "foo" }`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's)
    - `meta.epoch`: Resource's `meta.epoch` value
  - `io.xregistry.version.updated`
    - `xid`: `/dirs/d1/files/f1/versions/v1`
    - `epoch`: Version's `epoch` value

### Update a Version attribute (not the default Version)

- Current default Version is `v1`
- Interaction:
  - `PATCH /dirs/d1/files/f1/versions/v2$details`
  - Body: `{ "name": "foo" }`
- Events:
  - `io.xregistry.version.updated`
    - `xid`: `/dirs/d1/files/f1/versions/v2`
    - `epoch`: Version's `epoch` value

### Create a new Version directly - not sticky

- Current default Version (v1) is not "sticky"
- Interaction:
  - `POST /dirs/d1/files/f1$details`
  - Body: `{}`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's)
    - `meta.epoch`: Resource's `meta.epoch` value
  - `io.xregistry.version.created`
    - `xid`: `/dirs/d1/files/f1/versions/v2`
    - `epoch`: Version's `epoch` value

### Create a new Version - sticky

- Current default Version (v1) is "sticky"
- Interaction:
  - `POST /dirs/d1/files/f1$details`
  - Body: `{}`
- Events:
  - `io.xregistry.resource.updated`
    - `xid`: `/dirs/d1/files/f1`
    - `epoch`: Resource's `epoch` value (the default Version's)
    - `meta.epoch`: Resource's `meta.epoch` value
  - `io.xregistry.version.created`
    - `xid`: `/dirs/d1/files/f1/versions/v2`
    - `epoch`: Version's `epoch` value

### Delete a Group

- Interaction:
  - `DELETE /dirs/d1`
- Events:
  - `io.xregistry.registry.updated`
    - `xid`: `/`
    - `epoch`: Registry's `epoch` value
  - `io.xregistry.group.deleted`
    - `xid`: `/dirs/d1`
  - `io.xregistry.resource.deleted` for each deleted Resource
    - `xid`: `/dirs/d1/files/f1`
  - `io.xregistry.version.deleted` for each deleted Version
    - `xid`: `/dirs/d1/files/f1/versions/v1`

### Creating a Group with a complete client HTTP message exchange

This will show the complete HTTP message exchange and full xRegistry events
generated.

Client Request:
```yaml
PUT /dirs/d1 HTTP/1.1
Host: example.com
Content-Type: application/json

{}
```

xRegistry Response:

```yaml
HTTP/1.1 201 Created
Location: https://example.com/dirs/d1
Content-Type: application/json
Date: Wed, 02 Jul 2025 12:00:01 GMT
xRegistry-txid: B9282-129301

{
  "dirid": "d1",
  "self": "https://example.com/dirs/d1",
  "xid": "/dirs/d1",
  "epoch": 1,
  "createdat": "2025-07-02T12:00:01Z",
  "modifiedat": "2025-07-02T12:00:01Z",

  "filesurl": "https://example.com/dirs/d1/files",
  "filescount": 0
}
```

Events Generated:

```yaml
{
  "specversion": "1.0",
  "type": "io.xregistry.registry.updated",
  "source": "https://example.com",
  "subject": "/",
  "id": "A234-1234-1234",
  "time": "2025-07-02T12:00:01Z",
  "xregtxid": "B9282-129301",

  "data": {
    "action": "io.xregistry.registry.updated",
    "registry": "https://example.com",
    "xid": "/",
    "time": "2025-07-02T12:00:01Z",
    "txid": "B9282-129301",
    "epoch": 2
  }
}
```

```yaml
{
  "specversion": "1.0",
  "type": "io.xregistry.group.created",
  "source": "https://example.com",
  "subject": "/dirs/d1",
  "id": "A432-4321-4321",
  "time": "2025-07-02T12:00:01Z",
  "xregtxid": "B9282-129301",
  "data": {
    "action": "io.xregistry.group.created",
    "registry": "https://example.com",
    "xid": "/dirs/d1",
    "time": "2025-07-02T12:00:01Z",
    "txid": "B9282-129301",
    "epoch": 1
  }
}
```
