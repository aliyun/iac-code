# 阿里云资源管理（Resource Management）ROS 参考

本页覆盖阿里云资源管理在 ROS 中的两类资源：`ALIYUN::ResourceManager::Role`（资源管理角色）与 `DATASOURCE::ResourceManager::ResourceGroup`（资源组查询数据源）。典型场景：在 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中声明 ResourceManager 角色，并通过 ResourceGroup 数据源查询已有资源组信息，把两者输出供模板其他部分引用。属性名、类型、必填项、约束与输出字段依据离线官方 `GetResourceType` 属性摘要及官方文档（来源见各资源节）。

适用边界：本页约束仅适用于上述两类资源，不得据此删除模板中既有的非目标资源；此覆盖不构成产品范围限制，其他 ResourceManager 资源类型或本页未覆盖的字段，需要时查询目标官方 schema。本页仅支撑模板生成与离线静态校验，不宣称云端库存、权限、可部署性或运行时健康已验证。

## 导航与查询顺序

1. 本页：两类资源的已核实属性、必填项、约束与输出字段，离线可用，优先使用。
2. 通用 ROS 模板结构、条件部署、函数用法与 Outputs 规范（所有输出必须定义 `Label`）：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
3. 本页未覆盖、任务必需但未确认的字段：用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})` 查询目标资源类型的官方 schema（`<类型>` 为完整 ROS 资源类型名）；不得凭字段名或 API/SDK 参数推断 ROS 层级。
4. 文档检索：`aliyun_doc_search(keywords=..., category_id=28850)`（ROS 文档类目）。

瞬时故障与回退：

- `GetResourceType` 元数据临时不可用属于瞬时故障：稍候重试同一调用一次；仍失败则如实报告临时故障，不得据此判定该 API 不受支持。
- 文档检索出现 DNS 解析失败（如 `[Errno -3] Temporary failure in name resolution`）同属临时网络故障，可稍候重试，避免反复重试。
- 网络不可用时：使用本页已核实字段完成模板；无法确认的字段明确标注“未核实，需查询官方 schema”，不得编造属性、取值或输出字段。

## 资源关系与典型场景

- `ALIYUN::ResourceManager::Role`：声明一个资源管理角色；必须提供信任策略 `AssumeRolePolicyDocument` 与角色名 `RoleName`。其属性中不含资源组字段，声明角色不依赖资源组。
- `DATASOURCE::ResourceManager::ResourceGroup`：查询已有资源组的信息，属于只读数据源，不创建资源组；查询结果通过输出属性暴露，经 `Fn::GetAtt` 供 Outputs 或其他资源属性引用。
- 两者没有固有依赖：角色属性不引用资源组查询结果，数据源属性也不引用角色；可在同一模板中独立声明、按需单独使用。
- 典型场景：声明角色（信任策略与角色名由调用方参数传入），并通过资源组数据源查询指定资源组，输出角色 `RoleId` 与资源组字段（如 `Name`、`AccountId`）供模板引用。

## 角色：ALIYUN::ResourceManager::Role

Properties 均位于 `Resources.<逻辑ID>.Properties` 下，为顶层字段，无嵌套配置对象：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `RoleName` | string | 是 | 角色名称 |
| `AssumeRolePolicyDocument` | map | 是 | 扮演该角色的信任策略内容（JSON 对象）；可经 `Ref` 引用 `Json` 类型参数传入。其内部结构属于策略文档本身，不是 ROS 属性嵌套，内部策略语法以官方 schema/文档为准 |
| `Description` | string | 否 | 角色描述 |
| `MaxSessionDuration` | integer | 否 | 角色最大会话时间，取值范围 3600–43200，默认 3600 |

可用输出属性（`Fn::GetAtt` 第二元素的合法取值）：`Arn`、`AssumeRolePolicyDocument`、`CreateTime`、`Description`、`MaxSessionDuration`、`RoleId`、`RoleName`、`UpdateDate`。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role

## 资源组数据源：DATASOURCE::ResourceManager::ResourceGroup

Properties 均位于 `Resources.<逻辑ID>.Properties` 下，为顶层字段，全部可选，无必填属性：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `ResourceGroupId` | string | 否 | 要查询的资源组 ID，长度 1–50 |
| `IncludeTags` | boolean | 否 | 查询结果是否包含资源组标签；需要标签结果时设为 `true` |
| `RefreshOptions` | string | 否 | `Never`（默认）在栈更新时不刷新结果，`Always` 会重新查询 |

string 属性可用 `{"Ref": "<已声明参数名>"}` 由调用方传值（如 `RefreshOptions`、`ResourceGroupId`）。

可用输出属性（`Fn::GetAtt` 第二元素的合法取值）：`AccountId`、`CreateDate`、`DisplayName`、`Name`、`RegionStatuses`、`ResourceGroupId`、`Status`、`Tags`。

易错点：

- 输出属性以官方列表为准（资源组名称对应 `Name`，而非 `ResourceGroupName`）；不得凭 RAM API/SDK 字段名推断或臆造未列出的属性。
- `Tags` 输出与 `IncludeTags` 对应；需要引用 `Tags` 时应显式将 `IncludeTags` 设为 `true`，未开启标签查询时不要假定能取到标签内容。
- `RefreshOptions` 只能取 `Always` 或 `Never`；若由参数传入，建议用参数的 `AllowedValues` 限定取值。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup

## 通用命名与引用约束

- 用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。用户指定的命名及未授权改动的部分必须保留。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`，以官方支持列表为准）。
- `Fn::GetAtt` 的合法目标：仅已声明资源（含数据源）的合法输出属性，写法 `{"Fn::GetAtt": ["<资源逻辑ID>", "<输出属性>"]}`；第一元素必须是已声明资源的逻辑 ID，参数与伪参数不能作为被取属性的资源，第二元素必须在该资源的输出属性列表内。
- 两个运算符的合法目标集合不同，必须分别核对，不得合并为同一组目标混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或其默认值（如 `MaxSessionDuration` 默认 3600，未要求时不写入）；该规则同样适用于参数定义，用户未要求时不添加 `Default` 等可选字段。用户明确指定的值即使等于服务默认值，也应显式写入对应 ROS 属性。常用可选能力（如 `Description`、`IncludeTags`、`RefreshOptions`）本页仅作介绍，仅在用户要求或任务需要时启用。
- 每个资源显式声明 `Properties` 对象，便于静态核对。
- 信任策略等敏感内容可由调用方以 `Json` 类型参数传入，并按需在参数定义中设置 `NoEcho: true` 避免回显。
- 参数元数据 `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters.<参数名>` 下对应参数的定义内，不是资源属性；只按用户明确指定的字段和值逐项填写，不擅自添加。参数元数据与分组规范见 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- Outputs 的 `Label` 规范见页首链接的 ROS 模板页；用户明确指定输出结构或字段时以用户要求为准。

## 条件与条件部署

- 条件部署：先声明 String 参数 `Environment`。以下条件可用 `Condition` 关联到资源及相应输出。

```json
{
  "Conditions": {
    "IsProduction": {
      "Fn::Equals": [
        {
          "Ref": "Environment"
        },
        "prod"
      ]
    }
  }
}
```

- 资源带 `Condition` 时，引用其属性的 Outputs 条目应使用相同条件，避免条件不成立时输出引用不存在的资源。

## 创建角色并查询资源组

调用方提供信任策略、角色名称和既有资源组 ID。模板分别输出角色 ID 和资源组名称。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "TrustPolicy": {
      "Type": "Json",
      "NoEcho": true
    },
    "RoleName": {
      "Type": "String"
    },
    "ResourceGroupId": {
      "Type": "String"
    }
  },
  "Resources": {
    "ManagedRole": {
      "Type": "ALIYUN::ResourceManager::Role",
      "Properties": {
        "AssumeRolePolicyDocument": {
          "Ref": "TrustPolicy"
        },
        "RoleName": {
          "Ref": "RoleName"
        }
      }
    },
    "ResourceGroupQuery": {
      "Type": "DATASOURCE::ResourceManager::ResourceGroup",
      "Properties": {
        "ResourceGroupId": {
          "Ref": "ResourceGroupId"
        }
      }
    }
  },
  "Outputs": {
    "RoleId": {
      "Label": {
        "zh-cn": "角色 ID",
        "en": "Role ID"
      },
      "Value": {
        "Fn::GetAtt": [
          "ManagedRole",
          "RoleId"
        ]
      }
    },
    "ResourceGroupName": {
      "Label": {
        "zh-cn": "资源组名称",
        "en": "Resource group name"
      },
      "Value": {
        "Fn::GetAtt": [
          "ResourceGroupQuery",
          "Name"
        ]
      }
    }
  }
}
```

说明：

- 角色仅写入两个必填属性；数据源仅写入查询所需的 `ResourceGroupId`，未写入任何可选默认值。`ResourceGroupId` 实际值须满足长度 1–50。
- `AssumeRolePolicyDocument` 经 `Ref` 引用 `Json` 参数，策略应只允许预期的主体扮演角色。`NoEcho` 用于隐藏参数展示，敏感参数及策略全文应避免作为栈输出。
- `Fn::GetAtt` 第一项与已声明逻辑 ID 一一对应，第二项均在对应资源的官方输出列表内（角色取 `RoleId`、资源组取 `Name`）；输出 `Label` 规范见页首链接的 ROS 模板页。

## 必要校验与未覆盖字段

- 交付前离线静态校验：用 Python `json` 模块解析模板；核对顶层结构（`ROSTemplateFormatVersion`、`Parameters`、`Conditions`、`Resources`、`Outputs`）、每个资源的 `Type` 与显式 `Properties`；每个 `Ref` 目标存在于 `Resources`/`Parameters` 或为支持的伪参数；每个 `Fn::GetAtt` 第一元素为已声明资源、第二元素在其官方输出属性列表内；必填属性齐全；枚举、范围与长度约束（`RefreshOptions`、`MaxSessionDuration`、`ResourceGroupId`）符合定义；条件关联一致；用户指定的逻辑 ID、参数名、参数类型与元数据、引用表达式及明确要求保留的内容逐项回读核对。
- 以上均为离线校验，仅证明模板结构与引用合法；不得宣称库存、权限、部署或运行时健康已验证。
- 未覆盖字段与版本差异应查询官方 schema/文档的时机：`AssumeRolePolicyDocument` 内部策略结构、`Ref` 对角色的返回值、省略 `ResourceGroupId` 时的查询行为、`RegionStatuses` 与 `Tags` 的具体嵌套结构，以及版本差异，均以目标资源类型官方 schema（`GetResourceType`）或上述官方页面为准，不得臆造。
