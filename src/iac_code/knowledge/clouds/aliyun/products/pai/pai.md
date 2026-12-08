# 人工智能平台 PAI

本页地址：`knowledge://clouds/aliyun/products/pai/pai.md`。覆盖 ROS 资源 `ALIYUN::PaiDswApi::Instance`（创建 PAI-DSW 实例）与数据源 `DATASOURCE::PaiDswApi::Instance`（按实例 ID 查询单个已有 DSW 实例），适用于编写与离线校验涉及这两类资源的原生 ROS 模板。必填属性、约束、嵌套路径、引用类型与输出属性已按官方 GetResourceType 属性摘要、官方资源页及仓库内资源目录核对（见「官方来源」）；摘要未覆盖的子字段与版本差异，使用前以目标官方 schema 为准。本页仅覆盖上述 DSW 资源，不代表 PAI 产品只有这些资源类型，其他资源按需查询官方资源目录；本页知识仅针对模板生成与离线校验层面，不代表规格库存、账号权限、部署结果或运行时健康已验证。

## 导航

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、资源引用、常用函数
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数化、AssociationProperty、Label

## 资源概览与关系

| 资源类型 | 用途 | Ref 返回 |
| --- | --- | --- |
| `ALIYUN::PaiDswApi::Instance` | 创建 PAI-DSW 实例 | `String`（实例 `InstanceId`，主标识属性） |
| `DATASOURCE::PaiDswApi::Instance` | 按 `InstanceId` 查询单个已有实例的信息 | `String \| Null` |

依赖方向：

- 数据源是只读查询，不创建或修改实例，依赖一个已存在的实例：`InstanceId` 由调用方通过参数提供（`Ref` 参数）或字面量给出，或取自同模板的创建资源（`Ref` 该资源或 `Fn::GetAtt` 其 `InstanceId`）；由引用关系自动建立依赖，无需额外 `DependsOn`。
- 创建资源启用 `UserVpc` 时关联 `ALIYUN::ECS::VPC`（`Properties.UserVpc.VpcId`）与 `ALIYUN::ECS::SecurityGroup`（`Properties.UserVpc.SecurityGroupId`）；`WorkspaceId` 关联 `ALIYUN::PAI::Workspace`。关联资源可在同模板声明或由外部提供。
- 访问地址类输出（`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl`）只能从创建资源获取，数据源不提供（见「易错差异」）。

## ALIYUN::PaiDswApi::Instance（创建实例）

### 必填属性（位于 Properties 下，均为 string）

| 属性 | 约束与说明 |
| --- | --- |
| `EcsSpec` | 实例的 ECS 规格。官方摘要未枚举可用规格值；取值由调用方提供或按官方文档/产品控制台确认，不得虚构。 |
| `ImageUrl` | 镜像地址。取值由调用方提供，或按官方镜像说明确认。 |
| `InstanceName` | 实例名称。仅允许字母、数字、下划线（`_`），长度 1–27；官方 `AllowedPattern` 为 `^[_a-zA-Z0-9]{1,27}$`。经参数提供时，调用方取值仍须满足同一约束。 |

### 可选属性（位于 Properties 下；仅在用户要求或条件必填时写入，不主动补默认值）

| 属性 | 类型 | 说明与嵌套字段 |
| --- | --- | --- |
| `Accessibility` | string | 工作空间内可见性。`AllowedValues`：`PUBLIC`（对工作空间内所有用户可见）、`PRIVATE`（仅本人及工作空间管理员可见）。 |
| `Datasets` | list | 数据集集合。已核实列表项字段 `DatasetId`、`MountPath`（均可选），完整路径 `Properties.Datasets[*].DatasetId` / `Properties.Datasets[*].MountPath`。 |
| `EnvironmentVariables` | map | 环境变量键值对。凭据由应用的密钥管理方案提供，避免在模板中写入或输出环境变量原文。 |
| `Labels` | list | 用户自定义标签。已核实列表项字段 `Key`、`Value`（均可选），完整路径 `Properties.Labels[*].Key` / `Properties.Labels[*].Value`。 |
| `SaveImage` | boolean | 是否在保存环境后关闭实例。 |
| `UserVpc` | map | 用户 VPC 配置。已核实子字段 `Properties.UserVpc.VpcId`（关联 `ALIYUN::ECS::VPC`）、`Properties.UserVpc.SecurityGroupId`（关联 `ALIYUN::ECS::SecurityGroup`），均可选；其他子字段未覆盖，使用前查询官方 schema。 |
| `WorkspaceId` | string | 所属工作空间 ID，关联 `ALIYUN::PAI::Workspace`；实例需归属指定工作空间时提供。 |

嵌套结构必须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；上表未覆盖的子字段不得凭字段名或 API/SDK 参数推断 ROS 层级，需要时查询目标官方 schema。

### 输出属性（Fn::GetAtt 可用）

`Accessibility`、`Datasets`、`EcsSpec`、`EnvironmentVariables`、`ImageUrl`、`InstanceId`、`InstanceName`、`InstanceUrl`、`JupyterlabUrl`、`Labels`、`PaymentType`、`TerminalUrl`、`UserVpc`、`WebIDEUrl`、`WorkspaceId`。

- `InstanceId` 为主标识属性，`Ref` 该资源返回实例 ID（字符串），常供数据源串联或栈输出引用。
- `InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl` 为访问地址，创建后通过 `Fn::GetAtt` 从本资源获取。
- `PaymentType` 仅是输出属性，不是可配置输入，不要写入 `Properties`。

## DATASOURCE::PaiDswApi::Instance（查询已有实例）

### 属性（位于 Properties 下）

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `InstanceId` | string | 是 | 要查询的 DSW 实例 ID。 |
| `RefreshOptions` | string | 否 | `Never`（默认）在栈更新时不刷新，`Always` 会重新查询。 |

### 输出属性（Fn::GetAtt 可用）

`Accessibility`、`Datasets`、`EcsSpec`、`ImageUrl`、`InstanceId`、`InstanceName`、`Labels`、`PaymentType`、`WorkspaceId`。

- 引用条件化数据源的输出使用同一 `Condition`。条件为假时，ROS 跳过创建数据源及相关输出。

## 易错差异

- 输出属性集不同：数据源输出是创建资源输出的子集，不含 `EnvironmentVariables`、`UserVpc`、`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl`。需要这些属性时必须对创建资源使用 `Fn::GetAtt`；对数据源写这些属性名会校验失败。
- 必填集不同：创建资源必填 `EcsSpec`、`ImageUrl`、`InstanceName`；数据源必填 `InstanceId`，不要混用。
- `InstanceName` 格式约束只作用于创建资源的 `Properties.InstanceName`；数据源输入没有 `InstanceName`。
- `RefreshOptions` 只属于数据源；`SaveImage`、`EnvironmentVariables`、`UserVpc` 等只属于创建资源的 `Properties`。
- `PaymentType` 是两者的输出属性，但都不是输入属性，不要写入 `Properties`。

## 典型场景：创建实例并按条件查询

创建 PAI-DSW 实例。`QueryMode` 为 `enabled` 时查询该实例并输出其 ID。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "QueryMode": {
      "Type": "String",
      "AllowedValues": [
        "enabled",
        "disabled"
      ]
    },
    "EcsSpec": {
      "Type": "String"
    },
    "ImageUrl": {
      "Type": "String"
    },
    "InstanceName": {
      "Type": "String"
    }
  },
  "Conditions": {
    "ReadDsw": {
      "Fn::Equals": [
        {
          "Ref": "QueryMode"
        },
        "enabled"
      ]
    }
  },
  "Resources": {
    "DswInstance": {
      "Type": "ALIYUN::PaiDswApi::Instance",
      "Properties": {
        "EcsSpec": {
          "Ref": "EcsSpec"
        },
        "ImageUrl": {
          "Ref": "ImageUrl"
        },
        "InstanceName": {
          "Ref": "InstanceName"
        }
      }
    },
    "DswQuery": {
      "Type": "DATASOURCE::PaiDswApi::Instance",
      "Condition": "ReadDsw",
      "Properties": {
        "InstanceId": {
          "Fn::GetAtt": [
            "DswInstance",
            "InstanceId"
          ]
        }
      }
    }
  },
  "Outputs": {
    "QueriedInstanceId": {
      "Condition": "ReadDsw",
      "Value": {
        "Fn::GetAtt": [
          "DswQuery",
          "InstanceId"
        ]
      }
    }
  }
}
```

- 无条件查询同栈新建实例：省略 `Condition` 字段，`InstanceId` 仍经 `Fn::GetAtt` 取自实例输出，依赖自动建立。
- 查询栈外已有实例：省去创建资源，`InstanceId` 改为 `{"Ref": "<实例ID参数名>"}` 或字面量，实例 ID 由调用方提供。
- 按本示例用模式参数区分环境时，每个环境条件用 `Fn::Equals`，第一操作数引用模式参数，第二操作数为对应环境值；需要开关的资源与输出通过各自的 `Condition` 字段关联同一条件，保持成对出现；条件为假时对应资源不创建、输出不生效。其他条件写法按用户要求与 ROS 官方函数定义选择，本示例模式不是全局必需结构。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。修改已有模板时保留用户命名与未授权改动的部分，不得因本页资源范围删除既有非目标资源。
- `Ref` 可以引用：已声明的资源、已声明的参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 只能获取已声明资源（含数据源）的合法输出属性，第一个元素必须是资源逻辑 ID，属性名必须在对应类型的输出属性列表中；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并或混用。
- 最小补齐：生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选属性默认值，也不主动添加参数元数据（如 `Default`、`AllowedValues`、`AllowedPattern`、`AssociationProperty`、`AssociationPropertyMetadata`），除非用户要求。可选能力可按上表介绍并注明启用条件。用户明确指定的取值（即使等于服务默认值）应显式写入对应 ROS 属性。
- 任务必需但本页未确认的字段（如未覆盖的嵌套子字段、`EcsSpec` 可用规格值），应查询目标官方 schema（官方资源页或 `ROS/GetResourceType` 元数据）；无法确认时在交付说明中注明，不写入未核实的参数取值、产品范围或部署结果。

## 模板编写与校验要点

离线校验清单：

- 模板为合法 JSON；`Type` 拼写精确为 `ALIYUN::PaiDswApi::Instance` / `DATASOURCE::PaiDswApi::Instance`，属性名拼写与本页一致。
- 创建资源三个必填 `Properties` 齐全，数据源 `InstanceId` 齐全；`InstanceName` 为字面量时须匹配 `^[_a-zA-Z0-9]{1,27}$`，经参数提供时调用方取值须满足同一约束。
- 枚举字段只取已核实值：`Accessibility` ∈ {`PUBLIC`, `PRIVATE`}；`RefreshOptions` ∈ {`Always`, `Never`}。
- 每个 `Fn::GetAtt` 的目标资源已在模板中声明，且属性名在该资源的输出属性列表内（注意创建资源与数据源集合不同）；`Ref` 目标为已声明资源、已声明参数或支持的伪参数。
- 条件在资源与输出间一致；引用可能为 null 的数据源输出时，输出与数据源使用同一 `Condition`。
- 只声明用户要求的资源与输出；逐项回读用户指定的逻辑 ID、参数名、属性引用与输出表达式，即使知识库示例使用另一种有效写法，也按用户约束输出。
- 运行本地 ROS 离线校验并确认无错误。离线校验通过只证明结构合法，不代表库存、权限、部署或运行时健康已验证。当前环境未提供校验工具（如 `aliyun_api` / `ValidateTemplate`）时，不要为同一校验反复加载 skill 重试；改用 JSON 解析与本清单逐项结构自检，并在交付说明中注明未执行自动离线校验。

## 查询顺序与重试

1. 字段核对优先使用本 Wiki 与仓库内离线提供的官方资源定义摘要/资源目录。
2. 摘要未覆盖的字段、嵌套结构或版本差异，查询对应官方资源页（见来源）或 `ROS/GetResourceType` 元数据。
3. `ROS/GetResourceType` 返回“暂时不可用”时，短暂等待后对同一调用重试一次；仍失败则报告临时故障，不得据此判定资源或 API 不受支持。
4. 文档搜索遇到网络故障（如 DNS 解析失败）时，回退到仓库内离线知识，不因此阻塞交付，也不得凭空补写字段。

## 官方来源

本页字段、必填性、AllowedValues、AllowedPattern、嵌套路径、引用类型与输出列表按以下来源核对：

- `ALIYUN::PaiDswApi::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance
- `DATASOURCE::PaiDswApi::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance
- 仓库内核验定义：`src/iac_code/pipeline/engine/architecture_metas/config.json`（资源目录：必填标记、嵌套字段、资源关联、主标识）、`src/iac_code/tools/cloud/aliyun/ros_validation/data/ros_resource_value_specs.json`（`Ref` / 属性值类型与输出属性列表，含官方页面证据快照）。
