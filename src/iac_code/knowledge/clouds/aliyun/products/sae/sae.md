# SAE（Serverless应用引擎）ROS 资源参考

本页（`knowledge://clouds/aliyun/products/sae/sae.md`）覆盖 SAE 命名空间相关的两个核心 ROS 资源：`ALIYUN::SAE::Namespace`（创建）与 `DATASOURCE::SAE::Namespace`（查询）。字段事实依据随附离线官方 ROS 文档摘要整理，出处见「官方来源」；用于指导原生 ROS JSON 模板生成与离线校验，不代表库存、权限、部署结果或运行时健康已验证。其他 SAE 资源类型不在本页覆盖范围内；未覆盖字段或版本差异应先查询目标官方 schema（ROS 资源目录与 `GetResourceType`）再写入。

## 导航与资源概览

- ROS 模板通用结构、函数、条件部署与最佳实践见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数元数据规范（`AssociationProperty`、`Label`、分组）见 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

| 资源类型 | 用途 | 必填属性 | 可用输出（`Fn::GetAtt`） |
| --- | --- | --- | --- |
| `ALIYUN::SAE::Namespace` | 创建 SAE 命名空间 | `NamespaceId`、`NamespaceName` | `NamespaceId` |
| `DATASOURCE::SAE::Namespace` | 查询已有 SAE 命名空间及其网络、环境详情 | 无（属性均可选） | 见数据源节列表 |

## 资源关系与依赖

- `ALIYUN::SAE::Namespace` 创建并管理命名空间；`DATASOURCE::SAE::Namespace` 只查询已存在的命名空间，不创建资源，并把查询结果作为输出属性暴露。数据源查询依赖目标命名空间已存在。
- 同栈先创建后查询时，将数据源的 `Properties.NamespaceId` 设为 `{"Fn::GetAtt": ["<命名空间资源逻辑ID>", "NamespaceId"]}`：既传入标识，又建立对创建资源的隐式依赖，保证先创建命名空间再执行查询；资源间无直接引用时，可用 `DependsOn` 显式声明依赖（见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) 的「资源引用」节）。查询栈外已有命名空间时，标识由参数或已知值传入。
- 创建资源输入 `NamespaceId` 的格式为 `regionId:logicalId` 或 `logicalId`；其输出 `NamespaceId` 的具体格式离线摘要未说明，链路对格式敏感时应先经官方文档或 ROS `GetResourceType` 核实。
- 引用与属性名必须与官方资源定义一致；`Fn::GetAtt` 的属性名只能取自目标资源的可用输出属性列表。

## ALIYUN::SAE::Namespace（创建命名空间）

用途：创建 SAE 命名空间。下列字段均直接位于 `Resources.<逻辑ID>.Properties` 下，为顶层字符串属性，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Properties.NamespaceId` | string | 是 | 示例采用公开 ROS 文档的 `RegionId:LogicalId`，如 `cn-hangzhou:test`。冒号后的短 ID 使用小写英文字母或数字。 |
| `Properties.NamespaceName` | string | 是 | 命名空间名称 |
| `Properties.NamespaceDescription` | string | 否 | 命名空间描述，仅在用户要求或条件触发时填写 |

可用输出属性（`Fn::GetAtt`）：仅 `NamespaceId`。该资源的 `Ref` 返回值未在离线摘要中覆盖，使用前查询官方 schema。

来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422>

## DATASOURCE::SAE::Namespace（查询命名空间）

用途：查询已存在的 SAE 命名空间，返回其网络与环境详情。下列字段均直接位于 `Resources.<逻辑ID>.Properties` 下，官方摘要中全部为可选：

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Properties.NamespaceId` | string | 否 | 要查询的命名空间 ID，可作查询条件 |
| `Properties.NameSpaceShortId` | string | 否 | 查询命名空间短 ID。最多 20 个小写英文字母或数字，无需地域前缀。注意 `NameSpace` 的大小写。 |
| `Properties.RefreshOptions` | string | 否 | `Never`（默认）在更新栈时不刷新，`Always` 会重新查询。 |

查询定位：`NamespaceId` 与 `NameSpaceShortId` 均为可选查询条件，官方摘要未给出必填组合约束；定位特定命名空间时可传入其中之一，同栈创建场景按下方示例经 `Fn::GetAtt` 引用创建资源的输出。两者能否同时传入及优先级未覆盖，需要时查询官方 schema，不臆造取值。`NamespaceId` 既是可选查询属性也是输出属性名，按上下文区分。

可用输出属性（`Fn::GetAtt`，含义与类型以官方文档为准）：

- 标识与归属：`NamespaceId`、`NamespaceName`、`NameSpaceShortId`、`BelongRegion`、`TenantId`、`UserId`
- 网络：`VpcId`、`VpcName`、`VSwitchId`、`VSwitchName`、`SecurityGroupId`
- 应用与变更：`AppCount`、`JumpServerAppId`、`JumpServerIp`、`LastChangeOrderId`、`LastChangeOrderRunning`、`LastChangeOrderStatus`
- 其他：`Description`、`NotificationExpired`

来源：<https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace>

## 典型场景示例

创建 SAE 命名空间后，在数据源中用其 `NamespaceId` 查询，再从数据源输出命名空间 ID。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "NamespaceId": {
      "Type": "String"
    },
    "NamespaceName": {
      "Type": "String"
    }
  },
  "Resources": {
    "SaeNamespace": {
      "Type": "ALIYUN::SAE::Namespace",
      "Properties": {
        "NamespaceId": {
          "Ref": "NamespaceId"
        },
        "NamespaceName": {
          "Ref": "NamespaceName"
        }
      }
    },
    "SaeQuery": {
      "Type": "DATASOURCE::SAE::Namespace",
      "Properties": {
        "NamespaceId": {
          "Fn::GetAtt": [
            "SaeNamespace",
            "NamespaceId"
          ]
        }
      }
    }
  },
  "Outputs": {
    "NamespaceId": {
      "Value": {
        "Fn::GetAtt": [
          "SaeQuery",
          "NamespaceId"
        ]
      }
    }
  }
}
```

要点：

- 数据源通过 `Fn::GetAtt` 引用命名空间资源的 `NamespaceId` 输出属性，定位刚创建的命名空间并建立依赖；属性名与官方资源定义一致。
- 需要暴露查询结果时，可另行输出数据源的合法属性，例如 `{"Fn::GetAtt": ["<数据源资源逻辑ID>", "NamespaceName"]}` 或 `VpcId`；只能使用上文列出的可用输出属性。
- 参数由调用方提供；示例仅声明用到的 `Type`，不主动添加可选元数据或默认值。示例只写必填属性，`NamespaceDescription`、`RefreshOptions` 等可选属性仅在用户要求时补充。

## 条件化查询模式

如果需要按环境控制查询，可声明 `Environment` 参数并让相关数据源及输出共用条件。

- 选择参数：`Type` 为 `String`，用 `AllowedValues` 枚举环境值，由调用方提供。
- 条件：在 `Conditions` 中为每个环境值声明一个条件，用 `Fn::Equals` 比较参数引用与环境字面值，第一操作数为 `{"Ref": "<选择参数名>"}`，第二操作数为对应环境值。
- 绑定：资源与输出通过 `"Condition": "<条件名>"` 引用已在 `Conditions` 中声明的条件名。

最短局部示例：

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

## 通用模板规则

1. 逻辑 ID 保留：用户明确指定的资源逻辑 ID 应逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的参数名、输出名及未授权改动部分同样必须保留。这是通用约束，不限于特定场景。
2. 引用运算符（两者合法目标不同，不得合并为同一组合法目标）：
   - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
   - `Fn::GetAtt`：只能获取已声明资源的合法输出属性，形式为 `["资源逻辑ID", "属性名"]`，属性名必须在该资源类型的可用输出列表内；不能把参数或伪参数作为被取属性的资源。
3. 属性取舍：资源显式给出 `Properties`；仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。可选能力可按需介绍并说明启用条件。
4. 元数据位置：`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径 `Parameters.<参数名>.AssociationProperty`），不属于 `Resources` 的 `Properties`；只按用户指定的字段和值填写。
5. 参数级字段：参数级字段（如 `Required`）是否受支持未在本页摘要中覆盖，使用前按 ROS 官方模板 `Parameters` schema 核实，不得凭资源属性规则推断参数级字段。
6. 范围边界：本页的资源类型约束只适用于本次涉及的资源，不得据此删除模板中既有的非目标资源；用户限定资源或输出范围时，不添加未授权内容。

## 易错差异

- 拼写：数据源短 ID 字段为 `NameSpaceShortId`（S 大写），不要写成 `NamespaceShortId`；`NamespaceId`、`NamespaceName` 的 s 小写；输出属性列表同样使用 `NameSpaceShortId`。属性名必须逐字匹配官方定义，不得自行“纠正”拼写。
- 必填差异：创建资源的 `NamespaceId` 必填且格式受限；数据源的 `NamespaceId` 可选。不得把数据源的可选性套用到创建资源。
- 输出集合差异：`VpcId`、`VSwitchId`、`SecurityGroupId` 等详情字段仅属于数据源输出；`ALIYUN::SAE::Namespace` 仅输出 `NamespaceId`，对其使用数据源属性名无效。

## 查询顺序与失败处理

1. 先读本页与知识库随附的离线官方资料；来源 URL 仅记录出处，不需要联网抓取。
2. 未覆盖字段、版本差异或任务必需但未确认的字段：查询目标官方 schema。用当前会话提供的阿里云 API 工具查询 ROS `GetResourceType` 元数据，调用形状为 `product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<目标资源类型>"}`；工具名以当前会话工具列表为准（技能文档记为 `aliyun_api`，也有会话提供 `aliyun_api_doc`），只调用列表中实际存在的工具。再用 `aliyun_doc_search`（ROS 文档 `category_id=28850`）补充；摘要不够时用 `web_fetch` 按「官方来源」节的 URL 获取官方完整文档。
3. 临时性失败（如 API 元数据暂不可用、DNS 解析失败）：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，并基于已核实的离线知识继续，不得据此判定 API 不受支持或文档不存在。
4. 文档搜索因网络或名称解析失败：改用离线资料，不反复重试网络请求。
5. 仍无法确认时，在交付说明中明确注明，不猜测取值。

## 必要校验

生成或修改模板后回读并逐项核对：

- JSON 可解析：写入 `template.json` 后回读并做本地 JSON 解析校验；没有在线模板校验 API 时改用本地校验。
- 资源类型与属性名逐字匹配官方定义（含 `NameSpaceShortId` 拼写与大小写）。
- 必填属性齐全：`ALIYUN::SAE::Namespace` 的 `NamespaceId`、`NamespaceName`。
- `Ref` / `Fn::GetAtt` / `Condition` 的目标均已声明且合法；`Fn::GetAtt` 属性名在对应资源类型的可用输出列表内；逐字使用用户指定的逻辑 ID、参数名、输出名与引用表达式。
- 数据源查询引用同模板命名空间时，指向已声明资源的合法输出属性。
- 用户指定的参数元数据与要求保留的内容无遗漏、无未授权改动；仅使用用户指定的资源与输出，未擅自添加可选默认值。

上述校验仅覆盖模板生成与离线知识，不代表库存、权限、部署或运行时健康已验证，交付中不得作此类承诺。

## 官方来源

以下 URL 为离线官方知识的来源出处记录；字段未覆盖或存在版本差异时，以官方文档与 `GetResourceType` 查询为准。

- `ALIYUN::SAE::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422
- `DATASOURCE::SAE::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace
