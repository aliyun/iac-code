# 弹性加速计算实例 EAIS（ROS 资源参考）

本页适用于在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中声明 EAIS 实例、查询已有实例信息，以及编写相关输出与条件，覆盖主干资源 `ALIYUN::EAIS::Instance` 与数据源 `DATASOURCE::EAIS::Instance`。字段按 main_sha `25359345` 对应的资源定义与离线官方 `GetResourceType` 摘要核对，版本变化时以官方 Schema 复核，来源见文末。本页约束仅适用于上述两个 EAIS 资源类型，不得据此删除或改写模板中的其他资源。本页结论仅覆盖模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 导航

| 页面 | 用途 |
|------|------|
| [eais.md](knowledge://clouds/aliyun/products/eais/eais.md)（本页） | EAIS 资源属性、输出与约束 |
| [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) | ROS 模板最佳实践：条件部署、常用函数、常用资源、Outputs |
| [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) | 参数规范：AssociationProperty、AssociationPropertyMetadata、Label、分组 |
| [index.md](knowledge://clouds/aliyun/products/index.md) | 产品知识与专题导航（产品归属不明时先查） |

字段级问题优先使用本页与随任务提供的离线官方摘要；仍无法确认时按「查找顺序与重试」查询在线元数据。

## 资源与数据源概览

| 类型 | 用途 | 必填属性（Properties 下） |
|------|------|------|
| `ALIYUN::EAIS::Instance` | 创建一个 EAIS 实例 | `CreateWithNotebook`、`InstanceType`、`SecurityGroupId`、`VSwitchId` |
| `DATASOURCE::EAIS::Instance` | 按 `InstanceId` 查询单个已有 EAIS 实例；只读，不创建或修改资源 | `InstanceId` |

资源关系与取值来源：

- 数据源查询结果字段可被模板 Outputs 或其他资源通过 `Fn::GetAtt` 引用。数据源 `InstanceId` 有两种合法来源：查询堆栈外已有实例时由已声明参数经 `Ref` 提供；查询同模板新建实例时用 `Fn::GetAtt` 引用已声明 `ALIYUN::EAIS::Instance` 资源的 `InstanceId` 输出，该引用同时表达资源间依赖。若改用 `Ref` 引用实例资源，先核实该资源类型 `Ref` 的返回值语义再决定写法。
- `SecurityGroupId`、`VSwitchId` 取值为已有安全组、交换机 ID，可由调用方参数提供，也可引用同模板声明的网络资源（如 `ALIYUN::ECS::SecurityGroup`、`ALIYUN::ECS::VSwitch`，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)「常用资源」）；不默认创建这些网络资源。
- 绑定/关联对象：两类资源的输出均含 `ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType`，反映关联客户端实例信息；但已核实的离线摘要未给出将 EAIS 实例绑定到 ECS 等客户端实例的输入属性，仓库内也无对应资源 Schema。写入任何绑定配置前，必须先通过 ROS `GetResourceType` 或官方文档核实对应资源 Schema，不得凭输出字段名或 API/SDK 参数推断 ROS 属性层级，不得虚构绑定资源或字段。

## ALIYUN::EAIS::Instance：创建实例

必填属性（均位于该资源的 Properties 下）：

| 属性 | 类型 | 说明 |
|------|------|------|
| `CreateWithNotebook` | Boolean | `true` 时调用 `CreateEaiJupyter` 创建带 Notebook 的实例，`false` 时调用 `CreateEai`；创建路径由该布尔值决定，必填且须显式给出，不能写成字符串；经参数引用时参数 `Type` 使用 `Boolean` |
| `InstanceType` | String | EAIS 实例规格，与 ECS 规格是不同体系；摘要未枚举可取值，取值须按目标官方 Schema 或产品文档确认，不得虚构或套用 ECS 规格 |
| `SecurityGroupId` | String | 安全组 ID |
| `VSwitchId` | String | 交换机 ID |

可选属性（按需启用，业务模板中不主动补默认值）：

| 属性 | 类型 | 说明与启用条件 |
|------|------|------|
| `EnvironmentVar` | List | 实例初始化时设置环境变量；完整路径 `ALIYUN::EAIS::Instance.Properties.EnvironmentVar`，是列表而非配置对象，列表项结构未被摘要覆盖，写入前查官方 Schema，不得凭字段名推断子字段 |
| `InstanceName` | String | 实例名称 |
| `PaymentType` | String | 资源付费类型，`AllowedValues: ["PayAsYouGo"]`（按量付费），写入其他取值非法 |
| `ResourceGroupId` | String | 资源组 ID |

## DATASOURCE::EAIS::Instance：查询已有实例

| 属性 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `InstanceId` | String | 是 | 待查询的弹性加速实例 ID；合法来源见「资源与数据源概览」 |
| `RefreshOptions` | String | 否 | 堆栈更新时数据源的刷新策略，`AllowedValues: ["Always", "Never"]`；`Never` 表示堆栈更新时不刷新，完整语义以官方文档为准；默认值离线摘要未给出，需要时查官方 Schema；仅在需要控制堆栈更新刷新行为时写入 |

数据源只读：声明它不会创建 EAIS 实例，不要把它当作创建资源使用；查询结果供 Outputs 或模板内其他资源引用。

## 可用输出属性（Fn::GetAtt）

按官方摘要，`ALIYUN::EAIS::Instance` 与 `DATASOURCE::EAIS::Instance` 的可用输出属性列表一致：

`ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType`、`CreateTime`、`InstanceId`、`InstanceName`、`InstanceType`、`JupyterUrl`、`ResourceGroupId`、`SecurityGroupId`、`VSwitchId`、`ZoneId`

- 通过 `Fn::GetAtt` 获取，例如 `{"Fn::GetAtt": ["<资源逻辑ID>", "ZoneId"]}`；被取属性的目标必须是已声明资源（含数据源资源），属性名必须在上表内。
- 已核实的输出列表不含 `Status`；不要凭 API/SDK 响应字段推断 ROS 输出属性。
- `Client*` 输出存在不代表模板已配置绑定；绑定属性须先核实（见概览）。

## 典型场景与最短局部示例

场景：在同一模板中用 `ALIYUN::EAIS::Instance` 声明新实例，用 `DATASOURCE::EAIS::Instance` 查询实例信息，并在 Outputs 返回查询结果字段。下例仅展示结构，尖括号为占位符，实际逻辑 ID 与取值以用户指定为准（非完整模板）：

```json
{
  "Resources": {
    "<创建实例逻辑ID>": {
      "Type": "ALIYUN::EAIS::Instance",
      "Properties": {
        "CreateWithNotebook": false,
        "InstanceType": "<实例规格>",
        "SecurityGroupId": "<安全组ID>",
        "VSwitchId": "<交换机ID>"
      }
    },
    "<查询实例逻辑ID>": {
      "Type": "DATASOURCE::EAIS::Instance",
      "Properties": {
        "InstanceId": { "Fn::GetAtt": ["<创建实例逻辑ID>", "InstanceId"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<查询实例逻辑ID>", "ZoneId"] }
    }
  }
}
```

- 属性值由调用方提供时，将各属性改为 `Ref` 对应已声明参数（`CreateWithNotebook` 对应 `Boolean` 参数，其余对应 `String` 参数）。
- 查询堆栈外已有实例时，把数据源的 `InstanceId` 改为 `{ "Ref": "<实例ID参数名>" }`。
- 需要按环境开关控制创建、查询与输出时，在 Conditions 中用 `Fn::Equals` 定义条件（第一操作数为参数 `Ref`，第二操作数为对应字面量），并在资源与输出上通过 `Condition` 引用已声明的条件名；条件部署与 Label 等通用写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 通用引用、命名与模板编写规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分必须保留。
- `Ref` 可以引用：已声明资源、已声明参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，须分别核对，不得合并为同一组规则。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `EnvironmentVar`、`InstanceName`、`ResourceGroupId`、`RefreshOptions`）可按启用条件介绍，是否写入以用户要求为准。
- 用户文字明确指定的资源模式、版本或规格须显式写入对应 ROS 属性，即使等于服务默认值。
- EAIS 资源类型约束只适用于本页两个资源类型，不据此删除或改写既有模板中的非目标资源。
- 参数元数据 `AssociationProperty`、`AssociationPropertyMetadata` 位于 Parameters 下对应参数的定义内，不写在资源 Properties 中，只按任务指定的字段和值填写；参数规范细节见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 已核实的常用参数关联（template-parameters.md 高频参考表）：安全组 ID 参数用 `ALIYUN::ECS::SecurityGroup::SecurityGroupId`，交换机 ID 参数用 `ALIYUN::VPC::VSwitch::VSwitchId`；EAIS `InstanceType` 不得借用 `ALIYUN::ECS::Instance::InstanceType`，EAIS 规格与 Boolean 参数的专用 AssociationProperty 未在现有知识中核实，需要时查官方 ROS 文档确认。
- 库存相关参数（如 EAIS `InstanceType`）必须参数化，不设 Default 和 AllowedValues，部署前通过可用性查询确定（见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。
- 任务必需但未确认的字段，先查询目标官方 Schema（见「查找顺序与重试」）；无法确认时在交付说明中写明未确认状态与查询目标，不得猜测取值或能力。

## 查找顺序与重试

1. 本页已覆盖的必填项、枚举与输出属性直接采用，无需联网查询。
2. 未覆盖的字段、列表项结构或版本差异：查官方 Schema `GetResourceType`（ROS：`product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<类型>"}`），使用当前环境可用的 API 工具（`aliyun_api` 或元数据工具 `aliyun_api_doc`）。
3. 文档检索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不足时 `web_fetch` 本页末尾的来源 URL。
4. 临时性失败（如 “temporarily unavailable”、DNS 解析失败）：短等待后对同一调用重试一次；仍失败则按临时故障处理，改用本页已核实字段或随任务提供的离线摘要完成本地校验，并在交付说明中写明未核实部分。不要据此判定 API 或资源类型不受支持，也不要凭记忆补写未核实字段；文档搜索出现网络失败时直接使用离线官方知识，不反复重试网络。

## 必要校验与易错点

离线校验清单：

1. 模板写入后回读，验证为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. `ALIYUN::EAIS::Instance` 的四个必填属性齐全且类型匹配（`CreateWithNotebook` 为 Boolean）；`DATASOURCE::EAIS::Instance` 的 `InstanceId` 已提供。
3. 枚举合法：`PaymentType` 仅 `PayAsYouGo`；`RefreshOptions` 仅 `Always`、`Never`。
4. `Fn::GetAtt` 的属性名在对应资源或数据源的可用输出列表内，且目标是已声明资源；`Ref` 目标为已声明资源、已声明参数或支持的伪参数。
5. 资源与输出上的 `Condition` 名已在 Conditions 中声明；`Fn::Equals` 操作数为参数 `Ref` 与字面量。
6. 用户指定的逻辑 ID、参数名与引用表达式逐项保留，未被改名或替换。

易错点：

- `CreateWithNotebook` 是布尔必填项，不能省略或写成字符串。
- `ZoneId` 是输出属性而非输入属性，不要写入 Properties。
- 数据源不是创建资源；`InstanceId` 必填，缺失即不合法。
- `EnvironmentVar` 是 list，列表项结构未核实前不要写入子字段。
- 不要把 `CreateEai` / `CreateEaiJupyter` 的 API 参数当作 ROS 属性；ROS 层级以 `GetResourceType` 为准。
- 不要凭 API/SDK 响应字段推断输出属性（如 `Status` 不在已核实输出列表内）。

## 校验边界

离线校验覆盖：JSON 可解析、必填/枚举/属性依赖核对、`Ref` / `Fn::GetAtt` 目标核对、用户指定内容的保留核对。离线校验通过不代表库存、权限、部署或运行时健康已验证；交付说明中不得作此类宣称。

## 未覆盖字段与官方来源

以下内容当前摘要未覆盖，写入前须查询目标官方 Schema 或官方文档：

- `InstanceType` 的可取值列表；
- `EnvironmentVar` 列表项结构；
- `JupyterUrl` 的返回条件；
- `RefreshOptions` 的默认值；
- EAIS 实例与 ECS 等客户端实例的绑定属性。

来源（离线官方知识，URL 记录出处）：

- `ALIYUN::EAIS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance
- `DATASOURCE::EAIS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance

字段核对基准：main_sha `25359345` 对应的资源定义与上述 `GetResourceType` 属性摘要。