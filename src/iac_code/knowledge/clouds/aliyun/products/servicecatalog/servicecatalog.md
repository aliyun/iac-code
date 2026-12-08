# 服务目录 ServiceCatalog ROS 资源参考

本页适用于在阿里云 ROS（资源编排服务）模板中声明服务目录 ServiceCatalog 资源的场景，覆盖 `ALIYUN::ServiceCatalog::ProductVersion` 与 `ALIYUN::ServiceCatalog::Constraint` 的资源关系、属性约束、输出属性与模板校验要点。字段、类型、必填项、枚举与取值范围以阿里云 ROS 官方资源文档核实为准（见文末「官方来源」）。本页仅支撑模板生成与模板校验（离线清单核对；具备云端执行条件时可用 `ValidateTemplate`），不宣称库存、权限、部署能力或运行时健康已验证；示例中出现的资源子集不构成产品能力限制，其他资源以官方 ROS 资源目录为准。

## 导航

共享 Wiki 专题：

- 产品知识索引与专题导航：[products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板结构、内置函数与条件部署：[ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数与条件定义、AssociationProperty/Label 规范：[ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- `TemplateType` 为 `RosTerraformTemplate` 时的 Terraform 模板规范与 ROS 集成：[ros/terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md)

本页章节：

- [资源关系与典型场景](#资源关系与典型场景)
- [启动约束资源（ALIYUN::ServiceCatalog::Constraint）](#启动约束资源aliyunservicecatalogconstraint)
- [产品版本资源（ALIYUN::ServiceCatalog::ProductVersion）](#产品版本资源aliyunservicecatalogproductversion)
- [模板编写通用规则](#模板编写通用规则)
- [配置启动约束与产品版本](#配置启动约束与产品版本)
- [校验与查询顺序](#校验与查询顺序)
- [官方来源](#官方来源)

## 资源关系与典型场景

典型场景：通过 ROS 模板为服务目录产品创建产品版本（`ALIYUN::ServiceCatalog::ProductVersion`），并对该产品配置启动约束（`ALIYUN::ServiceCatalog::Constraint`）为最终用户启动该产品指定执行角色。

- 两个资源都不创建产品或产品组合：`Constraint` 的 `Properties.ProductId` 与 `Properties.PortfolioId` 必须指向已存在的产品及其所属产品组合；`ProductVersion` 的 `Properties.ProductId` 必须指向已存在的产品。
- `ProductVersion` 的模板来源由 `Properties.TemplateType` 与 `Properties.TemplateUrl` 共同确定，两者均必填，且 `TemplateType` 必须与 `TemplateUrl` 所指模板的实际类型一致。
- 两个资源之间没有直接属性依赖；同模板使用时通常共享同一既有产品 ID。产品 ID、产品组合 ID 等前置对象标识由调用方提供，通常以参数声明并通过 `Ref` 传入，不得在模板中固化猜测的 ID。
- 若产品或产品组合由同一模板内其他资源创建，可用 `Ref` 引用其逻辑 ID，必要时用 `DependsOn` 显式声明创建顺序。
- 产品组合或产品尚不存在且不由本模板创建时，需先通过控制台、API 或其他途径创建；本页不覆盖创建产品组合/产品的资源类型，ServiceCatalog 的其他资源类型未在此覆盖，需要时查询官方资源目录与对应资源文档。

## 启动约束资源（ALIYUN::ServiceCatalog::Constraint）

`ALIYUN::ServiceCatalog::Constraint` 用于设置启动约束，将产品在指定产品组合中的启动操作绑定到已有 RAM 角色。为角色配置产品模板实际所需的权限。下列属性均位于该资源的 `Properties` 下：

| 属性路径 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `Properties.ConstraintType` | string | 是 | 约束类型，固定取值 `Launch`（启动约束）；经参数传入时参数值也须为 `Launch` |
| `Properties.Config` | map | 是 | 约束配置，官方格式 `{ "LocalRoleName": "<role_name>" }`，`<role_name>` 为角色名占位符，实际值由调用方提供 |
| `Properties.PortfolioId` | string | 是 | 产品组合 ID，须指向已存在的产品组合 |
| `Properties.ProductId` | string | 是 | 产品 ID，须指向该产品组合下已存在的产品 |
| `Properties.Description` | string | 否 | 约束描述，长度 1–128 个字符 |

嵌套说明：`LocalRoleName` 是 `Properties.Config` 这个 map 内的键（完整路径 `Properties.Config.LocalRoleName`，string），不是 `Properties` 的直接子属性。

可用输出属性（`Fn::GetAtt`）：`ConstraintId`（约束的资源标识，可在 Outputs 中返回）。

## 产品版本资源（ALIYUN::ServiceCatalog::ProductVersion）

`ALIYUN::ServiceCatalog::ProductVersion` 用于为已有产品创建产品版本。下列属性均位于该资源的 `Properties` 下。

必填属性：

| 属性路径 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Properties.ProductId` | string | 产品版本所属产品的 ID，须指向已存在的产品 |
| `Properties.ProductVersionName` | string | 产品版本名称 |
| `Properties.TemplateType` | string | 产品模板类型，枚举：`RosTerraformTemplate`（ROS 支持的 Terraform 模板）、`RosStandardTemplate`（ROS 标准模板）；必须与 `Properties.TemplateUrl` 所指模板的实际类型一致 |
| `Properties.TemplateUrl` | string | 模板 URL |

可选属性（按需填写，不主动补齐默认值）：

| 属性路径 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Properties.Active` | boolean | 是否激活该产品版本 |
| `Properties.Description` | string | 产品版本描述，长度 1–128 个字符 |
| `Properties.Guidance` | string | 推荐信息，枚举：`Default`（不提供推荐信息，默认值）、`Recommended`、`Latest`、`Deprecated`；其余枚举值的语义以官方文档为准 |

可用输出属性（`Fn::GetAtt`）：`Active`、`CreateTime`、`Description`、`Guidance`、`ProductId`、`ProductVersionId`、`ProductVersionName`、`TemplateType`、`TemplateUrl`。

- `ProductVersionId` 是产品版本的资源标识，可在 Outputs 中返回。
- `ProductId` 同样是合法输出属性，可用 `Fn::GetAtt` 返回该版本所属产品的 ID；不要误以为只有 `ProductVersionId` 可取。

## 模板编写通用规则

- 命名保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；参数名、输出名等用户指定命名同样逐字保留。
- 引用规则（两个运算符的合法目标集合不同，必须分别核对，不得合并为同一组规则）：
  - `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数；支持的伪参数集合以 ROS 官方文档为准。
  - `Fn::GetAtt` 只能获取已声明资源的合法输出属性（见上文各资源的输出属性列表）；不能把参数或伪参数作为被取属性的资源，也不能获取未列出的属性。
- 最小填写：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Active`、`Description`、`Guidance`）；可选能力可以介绍并说明启用条件，仅在用户需要且满足条件时写入模板。
- 显式落实指定值：用户用文字指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户未授权改动的既有内容必须保留。
- 范围边界：任务涉及的资源类型约束只适用于本次涉及的资源，不据此删除模板中既有的非目标资源；某次场景的选择（如参数取值、环境开关）不能推广为产品的全局限制。
- 层级区分：参数元数据（如 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数的定义内，不属于资源 `Properties`，只按用户指定的字段和值填写；不得凭字段名或 API/SDK 参数推断 ROS 属性层级。敏感配置经参数传入时，可按需对该参数设置 `NoEcho: true`。
- 取值由调用方提供：`Config`、`PortfolioId`、`ProductId`、`TemplateUrl` 等取值由调用方提供，不在文档或模板中固化具体 ID、URL 或角色名。
- 条件部署属 ROS 通用能力：在 `Conditions` 中用 `Fn::Equals` 比较参数与允许值，并在资源与 Outputs 上挂对应 `Condition`，即可按开关条件创建；这不是 ServiceCatalog 特有约束，详见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 未确认字段：任务必需但本页未覆盖或取值不确定的字段，先查询目标官方 schema（`GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中写明，不引入未经核实的参数值、部署能力或云端执行结果。

## 配置启动约束与产品版本

已有产品、产品组合、RAM 角色和模板 URL 由调用方提供。`TemplateType` 须与受信任的 `TemplateUrl` 指向的模板类型一致，避免在 URL 中包含凭证。角色必须能够执行选定产品版本所需的操作。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "ProductId": {
      "Type": "String"
    },
    "PortfolioId": {
      "Type": "String"
    },
    "LaunchRoleName": {
      "Type": "String"
    },
    "ProductVersionName": {
      "Type": "String"
    },
    "TemplateType": {
      "Type": "String",
      "AllowedValues": [
        "RosStandardTemplate",
        "RosTerraformTemplate"
      ]
    },
    "TemplateUrl": {
      "Type": "String"
    }
  },
  "Resources": {
    "LaunchConstraint": {
      "Type": "ALIYUN::ServiceCatalog::Constraint",
      "Properties": {
        "Config": {
          "LocalRoleName": {
            "Ref": "LaunchRoleName"
          }
        },
        "ConstraintType": "Launch",
        "PortfolioId": {
          "Ref": "PortfolioId"
        },
        "ProductId": {
          "Ref": "ProductId"
        }
      }
    },
    "ProductVersion": {
      "Type": "ALIYUN::ServiceCatalog::ProductVersion",
      "Properties": {
        "ProductId": {
          "Ref": "ProductId"
        },
        "ProductVersionName": {
          "Ref": "ProductVersionName"
        },
        "TemplateType": {
          "Ref": "TemplateType"
        },
        "TemplateUrl": {
          "Ref": "TemplateUrl"
        }
      }
    }
  },
  "Outputs": {
    "ConstraintId": {
      "Label": "启动约束 ID",
      "Value": {
        "Fn::GetAtt": [
          "LaunchConstraint",
          "ConstraintId"
        ]
      }
    },
    "ProductVersionId": {
      "Label": "产品版本 ID",
      "Value": {
        "Fn::GetAtt": [
          "ProductVersion",
          "ProductVersionId"
        ]
      }
    }
  }
}
```

## 校验与查询顺序

1. 属性核对顺序：本页 → 随任务提供的离线官方知识 → 环境提供的阿里云文档/API 元数据工具（如 `aliyun_doc_search`、`aliyun_api_doc`）检索目标资源的官方文档或属性摘要；若环境提供 API 执行工具，可调用 ROS `GetResourceType`（`ResourceType` 为目标资源类型）获取实时 schema → 文末官方文档 URL。可用工具与入参以当前环境实际工具列表为准，不要假设存在未提供的调用工具。
2. 瞬时失败处理：`GetResourceType`、`ValidateTemplate` 等 API 元数据查询暂时不可用时，短等待后对同一调用重试一次，不得跳过重试直接下结论；仍失败则如实报告临时故障，不得据此判定 API 不受支持。文档搜索遇网络/DNS 解析失败时，回退到已核实的离线知识，不无限重试。
3. 离线校验清单：JSON 可解析；`ROSTemplateFormatVersion` 为 `2015-09-01`；所有 `Ref` / `Fn::GetAtt` 目标均已声明且属性合法；`Condition` 名称已在 `Conditions` 中声明；必填属性齐全，枚举与长度约束满足。
4. 云端校验：`ValidateTemplate` 是云端 API，`aliyun_api_doc` 等元数据/文档工具只能查询其文档，不能执行校验；元数据查询瞬时失败与环境缺少云端执行能力是两回事，前者按第 2 条重试与报告，后者如实说明即可。仅当环境提供云端执行能力时调用 ROS `ValidateTemplate` 校验模板结构与语法；否则完成上述离线清单，并在交付说明中写明未执行云端校验。校验通过不代表产品组合、产品或角色已存在、权限充足或部署与云端执行必然成功，证明范围以本页开头声明为准。

## 官方来源

- `ALIYUN::ServiceCatalog::Constraint`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint
- `ALIYUN::ServiceCatalog::ProductVersion`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion

本页字段摘要来自上述官方资源文档对应的离线 schema（ROS 资源目录与 `GetResourceType` 属性摘要）。未覆盖字段或版本差异应在写入模板前查询上述官方来源确认。
