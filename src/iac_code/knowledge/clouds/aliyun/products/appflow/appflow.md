# AppFlow ROS 产品参考

## 适用范围

本页适用于在阿里云 ROS 原生模板中创建 AppFlow 流程与查询用户授权配置，覆盖已核实的资源 `ALIYUN::AppFlow::Flow` 与数据源 `DATASOURCE::AppFlow::UserAuthConfigs`：属性清单、资源依赖、条件约束、引用规则与校验方式。字段、类型、枚举与约束以官方 ROS 文档核实后的摘要为准（来源见文末），本页不转录完整 schema。其他 AppFlow 资源类型或字段使用前应查询官方 ROS 资源目录与对应 schema；本页结论不推广为整个产品的全局限制。本页仅支撑模板生成与离线校验，不代表资源库存、账号权限、部署结果或运行时健康已验证。

## 导航与查询顺序

- 本页地址：`knowledge://clouds/aliyun/products/appflow/appflow.md`。生成或修改模板前，必读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、常用函数、Outputs 规范），本页不重复通用函数说明；产品归属不明时查 [产品导航](knowledge://clouds/aliyun/products/index.md)；也可用 `grep` 在 `knowledge://` 内确认其他页面是否覆盖目标资源。
- 字段核实顺序：本页已核实清单 → `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` → `aliyun_doc_search(keywords="<资源类型或属性>", category_id=28850)` → 各资源节的官方文档链接。
- 工具边界：`aliyun_api_doc` 只查询 API 元数据（product+action+version，如 `ros` / `GetResourceType` / `2019-09-10`），不能执行业务调用；`GetResourceType`、`ValidateTemplate` 的实际调用需要 `aliyun_api` 工具。环境未暴露 `aliyun_api` 时只能完成离线校验，并在交付说明中如实注明，不得宣称已通过在线模板校验。

## 资源与数据源清单

| ROS 类型 | 用途 | 必填属性（Properties 下） | 已核实输出属性（Fn::GetAtt） |
| --- | --- | --- | --- |
| `ALIYUN::AppFlow::Flow` | 创建或更新 AppFlow 流程（写入型资源） | `FlowName` | `FlowId`、`WebhookAddress` |
| `DATASOURCE::AppFlow::UserAuthConfigs` | 按连接器查询已有用户授权配置（只读数据源） | `ConnectorId` | `AuthConfigIds`、`AuthConfigs` |

数据源只读取云上已有数据，不创建或修改授权配置；创建 Flow 也不会自动产生授权配置。

## 资源关系与依赖

- `ALIYUN::AppFlow::Flow` 属 `ALIYUN::` 资源命名空间；`DATASOURCE::AppFlow::UserAuthConfigs` 属 `DATASOURCE::` 数据源命名空间。数据源依赖调用方传入已存在的 `ConnectorId`，查询有结果的前提是目标连接器下已存在授权配置。
- 已核实属性清单中，Flow 没有任何直接引用授权配置 ID 或该数据源输出的属性；两者在模板中独立声明，不存在属性级强制依赖，不得虚构 Flow 对 `AuthConfigIds` 的属性绑定。
- 业务层面的条件性依赖：当流程使用需要用户授权的连接器时，流程运行依赖已存在的授权配置。若需在流程内容中使用授权信息，属于 Flow 的 `Properties.Template` / `Properties.Parameters` 映射内部结构；该结构未在离线官方资料中核实，写入前必须查询目标官方 schema，不得凭字段名或 API/SDK 参数名推断 ROS 层级。
- 模板内引用顺序：先声明数据源资源，其他资源或 `Outputs` 再通过 `Fn::GetAtt` 取其输出（如 `AuthConfigIds`）。属性或输出中通过 `Ref` / `Fn::GetAtt` 引用另一资源时，ROS 形成隐式依赖，先处理被引用方（如先完成数据源查询，再创建流程）；数据源本身不依赖 Flow。隐式依赖无法表达的顺序关系用 `DependsOn` 声明，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## ALIYUN::AppFlow::Flow 常用字段

以下属性均位于资源的 `Properties` 下：

| 属性路径 | 类型 | 必填性 | 约束与启用条件 |
| --- | --- | --- | --- |
| `Properties.FlowName` | string | 必填 | 流程名称。长度/字符约束离线摘要未给出，需要时查官方 schema，不得虚构限制。 |
| `Properties.FlowDesc` | string | 可选 | 流程描述。 |
| `Properties.FlowId` | string | 条件必填 | 更新已有流程或创建新流程版本时必填；仅新建流程时不填。 |
| `Properties.FlowStatus` | string | 可选 | 枚举 `Enable`（启用）/ `Disable`（停用），取值逐字使用枚举。 |
| `Properties.LaunchFlow` | boolean | 可选 | 是否启动流程。 |
| `Properties.Parameters` | map | 可选 | 流程模板参数；使用时条目数 1–200（Length Min 1 / Max 200）。官方摘要另有使用条件但摘录不完整，启用前查官方 schema 确认；键值内部结构未核实。 |
| `Properties.Template` | map | 可选 | 流程模板内容；内部嵌套结构未核实，使用前查官方 schema。 |
| `Properties.TemplateId` | string | 可选 | 从模板中心（Template Center）的模板创建流程时指定。 |

条件规则与易错差异：

- `Properties.FlowId` 是输入属性，仅用于更新流程或创建新版本时指定目标流程，与输出属性 `FlowId` 同名不同义；获取新建流程 ID 用输出属性 `FlowId`，不要回填 `Properties.FlowId`。
- `FlowStatus` 是字符串枚举（只能取 `Enable` / `Disable`），`LaunchFlow` 是 boolean，两者为不同字段，不得混用取值或互相替代，不要把 boolean 写成字符串。
- `TemplateId` 与 `Template` 的组合或互斥关系未在来源中核实，不要臆断。
- 输出属性（`Fn::GetAtt` 可取）：`FlowId`（创建后返回的流程 ID）、`WebhookAddress`；输出的具体类型与结构以官方 schema 为准。
- `FlowId`、`WebhookAddress` 属于 Flow 的输出，`AuthConfigIds`、`AuthConfigs` 属于数据源的输出；`Fn::GetAtt` 必须指向对应的已声明资源，不得跨资源混用。
- 来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow

## DATASOURCE::AppFlow::UserAuthConfigs 常用字段

用于按连接器查询已有的用户授权配置。以下属性均位于 `Properties` 下：

| 属性路径 | 类型 | 必填性 | 约束与启用条件 |
| --- | --- | --- | --- |
| `Properties.ConnectorId` | string | 必填 | 连接器 ID，由调用方提供。 |
| `Properties.AuthConfigNames` | list | 可选 | 按授权配置名称过滤，列表项为名称字符串；使用时条目数 1–20（Length Min 1 / Max 20）。 |
| `Properties.RefreshOptions` | string | 可选 | 栈更新时数据源的刷新策略；枚举 `Always` / `Never`，`Never` 表示栈更新时不刷新数据源。`Always` 的完整语义离线摘要截断，以官方文档为准。 |

- 输出属性（`Fn::GetAtt` 可取）：`AuthConfigIds`（查询到的用户授权配置 ID）、`AuthConfigs`（查询到的用户授权配置信息）；输出的元素类型与内部结构未在本页核实，需要逐字段使用时先查官方 schema，不得凭字段名推断。
- `RefreshOptions` 仅在栈更新场景生效，取值只能是 `Always` 或 `Never`。
- 来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs

## 典型场景：创建流程并引用用户授权配置

在同一 ROS 模板中创建流程，并查询、引用用户授权配置。两个资源独立声明，数据源结果通过 `Outputs` 暴露。最短局部结构示例（占位符仅示意结构，交付时替换为用户指定的逻辑 ID 与参数名，不得沿用占位符或示例名；示例只写必填属性，可选属性按用户要求或启用条件补充）：

```json
{
  "Resources": {
    "<AuthConfigsLogicalId>": {
      "Type": "DATASOURCE::AppFlow::UserAuthConfigs",
      "Properties": { "ConnectorId": { "Ref": "<ConnectorIdParam>" } }
    },
    "<FlowLogicalId>": {
      "Type": "ALIYUN::AppFlow::Flow",
      "Properties": { "FlowName": { "Ref": "<FlowNameParam>" } }
    }
  },
  "Outputs": {
    "<FlowIdOutput>": {
      "Value": { "Fn::GetAtt": ["<FlowLogicalId>", "FlowId"] }
    },
    "<AuthConfigIdsOutput>": {
      "Value": { "Fn::GetAtt": ["<AuthConfigsLogicalId>", "AuthConfigIds"] }
    }
  }
}
```

- 授权配置信息写入 `Properties.Parameters` / `Properties.Template` 的具体键与层级以官方 schema 为准，未核实前不得写入。
- 条件创建：ROS 模板可用 `Conditions` + `Fn::Equals` 按参数取值决定是否创建资源或执行数据源查询。资源声明 `Condition` 后，引用该资源输出的 `Outputs` 应使用相同 `Condition`；条件不满足时数据源不执行查询，依赖其输出的其他资源或输出也应置于一致的条件之下。用户明确指定表达式写法（如操作数顺序、引用目标）时按用户约束输出，即使存在另一种等价有效写法。条件部署通用写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符不是命名建议。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法输出属性（第一个元素为资源逻辑 ID，第二个为属性名）；参数和伪参数不能作为被取属性的资源。
- 上述两条引用规则的合法目标集合不同，必须分别核对，不得混用或合并为同一组规则；即使知识库示例使用另一种有效写法，也按用户明确指定的引用目标输出。

## 模板编写约束

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或默认值。本页介绍的可选能力（如 `FlowStatus`、`LaunchFlow`、`RefreshOptions`、`AuthConfigNames`、`TemplateId`）须说明启用条件，仅在用户要求或场景明确需要时写入。
- 用户明确指定的取值即使等于服务默认值，也要显式写入对应 ROS 属性；用户指定的命名及未授权改动的部分必须保留，不据本页资源范围删除既有非目标资源。
- 每个资源显式写出 `Properties`；用户要求参数由调用方提供时不设置默认值。
- 嵌套字段写明所属资源与完整属性路径（如 `ALIYUN::AppFlow::Flow` 的 `Properties.Parameters`），区分 Properties、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 不引入未经核实的取值、枚举、长度约束或产品范围；官方摘要未给出的限制（如名称长度上限）不要自行编造。任务必需但本页未确认的字段应先查询目标官方 schema，无法确认时在交付说明中写明。

## 校验与重试

离线校验（必做）：

1. 模板写出后回读，可被 JSON/YAML 解析（如 python3 `json.load`）；`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. `Resources`、`Parameters`、`Outputs` 与用户要求一致；资源类型、属性名与官方 schema 一致；必填与条件必填属性齐全（如更新流程或创建新版本时的 `FlowId`）。
3. 枚举与范围合法：`FlowStatus` 取 `Enable` / `Disable`；`RefreshOptions` 取 `Always` / `Never`；`Parameters` 使用时 1–200 项；`AuthConfigNames` 使用时 1–20 项。
4. 逐项核对 `Ref` / `Fn::GetAtt` 表达式：目标资源或参数已声明，`Fn::GetAtt` 属性在该资源的合法输出清单内，两个运算符按各自合法目标分别核对。
5. 条件创建时，资源与相关输出的 `Condition` 一致。

在线校验（`aliyun_api` 可用时）：`aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`；`TemplateURL` 支持当前工作目录内的本地文件路径。不可用时只完成离线校验并如实注明，不宣称云端校验已通过。

瞬时失败重试：

- `GetResourceType` 元数据暂时不可用时，短暂等待后原样重试同一调用一次；仍失败则如实报告瞬时故障，改用已核实知识继续，不得把该 API 或产品当作不受支持，也不要反复重试。
- `aliyun_doc_search` 或校验调用出现域名解析失败（如 `[Errno -3] Temporary failure in name resolution`）属网络瞬时故障，可重试一次或降级到本地知识与离线官方资料；不得因检索失败而凭记忆虚构字段。

上述校验仅证明模板生成与离线/模板校验通过，不代表资源库存、账号权限、部署结果或运行时健康已验证。

## 未核实项

任务需要时查询官方文档或 `GetResourceType` schema，无法确认则说明，不得臆造：

- `Parameters`、`Template` 两个 map 的内部键值结构，以及 `Parameters` 被截断的使用条件说明；
- `AuthConfigIds`、`AuthConfigs`、`FlowId`、`WebhookAddress` 等输出的类型与元素结构；
- 各资源 `Ref` 的返回值；
- `TemplateId` 与 `Template` 的组合或互斥关系；
- 授权配置 ID 写入 `ALIYUN::AppFlow::Flow` 的具体属性路径；
- `FlowName` 的长度/字符约束与 `RefreshOptions` 取值 `Always` 的完整语义。

## 官方来源

- `ALIYUN::AppFlow::Flow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow
- `DATASOURCE::AppFlow::UserAuthConfigs`：https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs

本页字段以上述官方 ROS 文档为准；版本差异或未覆盖字段以最新官方 schema 为准。
