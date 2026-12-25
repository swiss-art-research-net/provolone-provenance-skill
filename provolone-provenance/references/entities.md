# Entities: project, digital object, software, service, person, group, place

The generic things that steps refer to. Each section has the shape, the example and the fields; ★ means the SHACL shape requires it (the shape files need not be read). Ids: `{base}project/{slug}`, `{base}digitalobject/[{kind}/]{slug}`, `{base}software/{slug}`, `{base}service/{slug}`, `{base}actor/{slug}`; child nodes `<id>/name`, `<id>/description`, `<id>/path`, `<id>/url`; every rule in [`common.md`](common.md). A node that appears inside another node needs its `type` and must be described in the same graph.

## Project

Shape PROM.15 (`crmpe:PE35_Project`). Example: [`project.jsonld`](../examples/recipes/project.jsonld).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | |
| Actor, actor role | SRDF.129, SRDF.130 | `crm:P01i_is_domain_of` (`PC14_carried_out_by`, with `crm:P02_has_range` and `crm:P14.1_in_the_role_of`) | if present: actor ★ and role ★ |
| URL | SRDF.369 | `crm:P02i_is_range_of` (`PC67_refers_to`, a Digital Reference) | if present: the URI ★ |

A URL is a Digital Reference, not an `Identifier` on the project (the shape only allows names there, [pletka#2](https://github.com/swiss-art-research-net/pletka/issues/2)). The YAML builder writes the project name, description and participants only.

## Digital object

Shape PROM.7 (`crmdig:D1_Digital_Object`). Example: [`digital-object.jsonld`](../examples/recipes/digital-object.jsonld).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | | `identified_by` (`Name`) | ★ |
| Identifier | LAF.10 | `identified_by` (`Identifier`: relative path, and a URL, see [`timestamps-and-urls.md`](timestamps-and-urls.md#online-urls-instead-of-local-files)) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ |
| Type | LAF.11 | `classified_as` | |
| Part of dataset | PROF.12 | `crm:P148i_is_component_of` | |

## Software

Shape PROM.17. It targets `crmdig:D1_Digital_Object`, not `D14_Software` ([pletka#1](https://github.com/swiss-art-research-net/pletka/issues/1)), so a software node is also checked as a digital object. Example: [`software.jsonld`](../examples/recipes/software.jsonld).

| Field | JSON-LD key | Required |
| --- | --- | --- |
| Name | `identified_by` (`Name`) | ★ |
| Identifier | `identified_by` (`Identifier`: path and URL) | ★ |
| Description | `referred_to_by` | ★ |
| Type | `classified_as` | |

## Service

Shape PROM.1 (`crmpe:PE1_Service`). Example: [`service.jsonld`](../examples/recipes/service.jsonld).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ |
| Type | LAF.11 | `classified_as` (e.g. a service type from `vocabulary.md`) | |
| Actor, actor role | SRDF.129, SRDF.130 | `crm:P01i_is_domain_of` | if present: actor ★ and role ★ |
| URL | SRDF.369 | `crm:P02i_is_range_of` (Digital Reference) | if present: the URI ★ |

## Person, group and place

No recipe and no example; the fields below are what the shapes require. They apply to an actor or place node that you describe in the graph with its own `type`: `E21_Person` (PROM.8), `E74_Group` (PROM.9), `E53_Place` (PROM.16). A bare IRI reference is not checked.

| Entity | Name (`identified_by`, `Name`) | Identifier (`identified_by`, `Identifier`) | Description (`referred_to_by`) |
| --- | --- | --- | --- |
| Person | ★ | ★ | |
| Group | ★ | ★ | ★ |
| Place | ★ | ★ | ★ |
