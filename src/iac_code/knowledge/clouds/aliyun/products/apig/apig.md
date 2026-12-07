# 云原生API网关（APIG）ROS 参考

本页覆盖阿里云 ROS 中云原生API网关（APIG）的服务资源 `ALIYUN::APIG::Service` 与服务数据源 `DATASOURCE::APIG::Service`，说明用途、属性约束、依赖写法、输出字段、易错差异与典型场景，适用于模板生成与离线校验。字段、必填项、枚举与输出属性以官方 ROS 资源文档及 GetResourceType 属性摘要的离线内容为准（来源见文末）；其他 APIG 资源类型（如网关实例本身）未在本材料中核实，使用前查询官方文档或 GetResourceType。本页知识路径：`knowledge://clouds/aliyun/products/apig/apig.md`。本页仅支撑模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 导航与查询顺序

相关 Wiki（共享页）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 模板最佳实践与校验/部署链路，生成模板前必读）；[产品导航](knowledge://clouds/aliyun/products/index.md)（产品归属与相关专题）；[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)（模板参数规范：AssociationProperty、Label、分组）。

1. 先读本页获取资源关系、必填项与条件约束。
2. 任务必需但本页未覆盖或描述截断的字段（清单见文末），查官方 schema：GetResourceType 属性摘要（ResourceType 分别为 `ALIYUN::APIG::Service`、`DATASOURCE::APIG::Service`）或官方资源文档。skill 给出的调用式为 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`，仅在当前工具列表提供 `aliyun_api` 时使用；若只提供 `aliyun_api_doc` 等元数据接口，改用实际可用的工具，不要调用不存在的工具。官方文档搜索用 `aliyun_doc_search`（ROS 传 category_id=28850）。仍无法确认时，在交付说明中标注未核实，不引入猜测的参数值、产品范围或部署结论，也不得据此放弃必填项核对。
3. 依赖联网的文档搜索（如 `aliyun_doc_search`）出现 DNS 解析失败等错误时属环境问题：不要反复重试同一搜索，改用本页离线官方知识与实际可用的元数据接口（如 `aliyun_api_doc`）。
4. API 元数据接口（如 GetResourceType）提示临时不可用时，按错误提示短暂等待后对同一调用重试一次；仍失败则如实报告临时故障并把相关字段标注为未核实，不得据此认定接口或资源不受支持。

## 资源用途与依赖关系

| 类型 | 用途 | 必填属性 |
| --- | --- | --- |
| `ALIYUN::APIG::Service` | 在已有云原生API网关实例下创建服务 | `GatewayId` |
| `DATASOURCE::APIG::Service` | 按 `ServiceId` 查询一个已有服务的详情，只读，不创建资源 | `ServiceId` |

- 同模板依赖链：网关 ID（参数）→ `ALIYUN::APIG::Service` → `DATASOURCE::APIG::Service` → `Outputs`。
- 数据源的 `ServiceId` 用 `Fn::GetAtt` 引用同模板服务资源的 `ServiceId` 时，引用表达式本身建立隐式依赖（ROS 先创建服务、后执行查询）；需要显式声明顺序时可在数据源上加 `DependsOn` 指向服务资源。
- 查询模板外已有服务时，数据源的 `ServiceId` 也可用 `Ref` 引用字符串参数，由调用方提供服务 ID。

## ALIYUN::APIG::Service 属性约束

以下均为该资源 `Properties` 下的顶层属性：

| 属性 | 类型 | 必填性 | 说明与约束 |
| --- | --- | --- | --- |
| `GatewayId` | string | 必填 | 已有云原生API网关的 ID，可用 `Ref` 引用已声明参数 |
| `SourceType` | string | 可选 | 服务来源类型，AllowedValues：`DNS`、`K8S`、`MSE_NACOS`、`FC3`、`SAE_K8S_SERVICE`、`VIP`、`AI`、`AGENT`；多条条件必填规则依赖该取值 |
| `ServiceName` | string | 条件必填 | 服务名称；`SourceType` 为 `VIP`/`DNS`/`AI` 时必须手动填写 |
| `GroupName` | string | 条件必填 | 服务分组名称；`SourceType` 为 `MSE_NACOS` 时必填 |
| `Namespace` | string | 可选 | `SourceType=K8S` 时表示 K8S 服务的命名空间；`MSE_NACOS` 下的语义离线摘要截断，使用前查官方 schema |
| `Addresses` | list | 可选 | 服务地址列表，长度约束 Min 0、Max 10；列表项内部结构未覆盖，使用前查官方 schema |
| `AiServiceConfig` | map | 可选 | AI 服务配置，仅 `SourceType=AI` 时适用；内部字段未覆盖，使用前查官方 schema |
| `Qualifier` | string | 可选 | 函数版本或别名；适用的来源类型离线摘要未注明，需要时查官方文档 |
| `ResourceGroupId` | string | 可选 | 资源组 ID |

## DATASOURCE::APIG::Service 属性约束

以下均为该数据源 `Properties` 下的顶层属性：

| 属性 | 类型 | 必填性 | 说明与约束 |
| --- | --- | --- | --- |
| `ServiceId` | string | 必填 | 待查询服务的 ID；引用写法见上文依赖关系 |
| `RefreshOptions` | string | 可选 | 栈更新时数据源的刷新策略，AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新该数据源；`Always` 的完整语义与默认值以官方文档为准 |

## Fn::GetAtt 输出属性与易错差异

- `ALIYUN::APIG::Service`：`Addresses`、`AiServiceConfig`、`GatewayId`、`GroupName`、`Namespace`、`Qualifier`、`ResourceGroupId`、`ServiceId`、`ServiceName`。
- `DATASOURCE::APIG::Service`：上述全部属性另加 `SourceType`。

易错差异：

- `SourceType` 仅是数据源的输出属性；对 `ALIYUN::APIG::Service` 资源执行 `Fn::GetAtt` 取 `SourceType` 不合法。`Fn::GetAtt` 只能使用对应类型上文列出的输出属性。
- `ServiceId`：资源侧仅为输出属性，不要写入其 `Properties`；数据源侧为必填输入属性。
- `ServiceName`、`GroupName` 在官方摘要中标注可选，但存在上表的条件必填规则，不要因“可选”而漏填。
- `RefreshOptions` 仅数据源支持。

## 典型场景：先创建服务，再按依赖顺序查询

在同一 ROS 模板中先声明服务资源；数据源的 `ServiceId` 用 `Fn::GetAtt` 引用服务资源的 `ServiceId`，按隐式依赖在服务创建完成后执行查询；最后在 `Outputs` 中用 `Fn::GetAtt` 引用数据源的返回字段。

最短结构示例（尖括号占位符仅示意结构，必须替换为用户指定的逻辑 ID、参数名、输出名与实际取值；创建服务时还需按 `SourceType` 补齐条件必填属性，示例不能直接部署）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<网关ID参数名>": { "Type": "String" }
  },
  "Resources": {
    "<服务资源逻辑ID>": {
      "Type": "ALIYUN::APIG::Service",
      "Properties": { "GatewayId": { "Ref": "<网关ID参数名>" } }
    },
    "<服务查询逻辑ID>": {
      "Type": "DATASOURCE::APIG::Service",
      "Properties": { "ServiceId": { "Fn::GetAtt": ["<服务资源逻辑ID>", "ServiceId"] } }
    }
  },
  "Outputs": {
    "<输出名>": { "Value": { "Fn::GetAtt": ["<服务查询逻辑ID>", "GatewayId"] } }
  }
}
```

## 命名与引用通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；本页占位示例不构成命名建议或固定引用写法，用户指定的引用表达式与目标优先于示例写法，即使示例使用另一种有效写法，也按用户约束输出。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性（见上文各类型清单），第一个元素必须是已声明资源的逻辑 ID；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得混用或合并为同一组规则。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值，也不主动添加用户未要求的资源或输出；典型场景仅为结构示意，其资源组合不是必须遵循的固定模式；可选能力（如 `Addresses`、`AiServiceConfig`、`RefreshOptions`、`ResourceGroupId`）仅在用户要求或满足启用条件时写入。
- 参数元数据 `AssociationProperty` 的取值必须已核实：先查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) 的高频参考表，表外取值按该页指引查官方文档。离线材料未覆盖 APIG 参数（如网关 ID）的 `AssociationProperty`，不得凭资源类型名拼造取值；即使模板规范要求为所有参数添加该字段，无法核实时也只省略该字段并在交付说明中注明未核实，`Label`、`Description` 等其余参数规范照常执行，不引入猜测值。
- 用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户未授权改动的既有内容必须保留。
- 嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 资源附带 `Condition` 时，引用该资源属性的 `Outputs` 应使用相同条件，避免条件不成立、资源未创建时仍引用其属性。

## 必要校验

- 模板可解析为合法 JSON；资源类型名逐字为 `ALIYUN::APIG::Service`、`DATASOURCE::APIG::Service`。
- 必填项齐全（资源 `GatewayId`；数据源 `ServiceId`）；枚举值在 AllowedValues 内；条件必填项按 `SourceType` 补齐；`Addresses` 列表长度不超过 10。
- `Ref` / `Fn::GetAtt` 目标均已声明，`Fn::GetAtt` 属性名在对应类型的输出属性清单内；用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留。
- 带 `Condition` 的资源与引用其属性的 `Outputs` 条件一致。
- 模板可通过 ROS 模板校验：离线结构校验，或官方 `ValidateTemplate`（提供 `aliyun_api` 的环境用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`；`TemplateURL` 支持当前工作目录内的本地文件路径，避免把大模板内容直接作为参数传递）；当前环境无云端 API 工具时，完成离线校验，云端校验交由宿主环境执行。

## 未覆盖字段与官方来源

本页未覆盖或描述截断的字段，使用前查询目标官方 schema（ROS GetResourceType 或下列官方资源文档），无法确认时在交付中明确说明：

- `Addresses` 列表项内部结构；`AiServiceConfig` 内部字段。
- `Namespace` 在 `MSE_NACOS` 下的完整语义；`Qualifier` 适用的来源类型。
- `RefreshOptions` 的 `Always` 完整语义与默认值。

官方来源：

- `ALIYUN::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service
- `DATASOURCE::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service