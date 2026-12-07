# 文件存储HDFS（DFS）

本页位于 `knowledge://clouds/aliyun/products/dfs/dfs.md`，适用于阿里云文件存储HDFS（DFS）原生 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）的生成、完善与离线校验，覆盖 `ALIYUN::DFS::FileSystem` 与 `ALIYUN::DFS::AccessRule` 的已核实属性、约束、依赖与输出。字段类型、必填性、枚举、范围与输出核对自文末官方 ROS 资源文档的离线 GetResourceType 摘要；摘要截断或未覆盖的内容已标注，生成前应查询目标官方 schema（GetResourceType）或官方原文确认，无法确认时如实说明，不得凭字段名或 API/SDK 参数推断 ROS 层级。本页只支撑模板生成与离线校验，不宣称库存、配额、权限、部署或运行时健康已验证。

## 导航与查询顺序

1. 生成或修改 DFS 模板前，先读本页，再读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 模板最佳实践、条件部署、常用函数、Outputs）与 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)（参数规范、AssociationProperty、Label、分组）。
2. 本页未覆盖或存疑的字段：查询 ROS 资源 schema，`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；仅有文档工具时用 `aliyun_api_doc(product="ROS", action="GetResourceType")`。
3. 资源类型或属性不熟悉：`aliyun_doc_search(keywords="ALIYUN::DFS::...", category_id=28850)`；摘要不足再 `web_fetch` 文末官方 URL。
4. 临时故障（元数据或搜索报 “temporarily unavailable”“name resolution” 等）：短暂等待后重试同一调用一次；仍失败则按临时故障如实报告，改用本页已核实字段继续并标注未确认项，不得把临时失败当作 API 不支持，也不反复重试。
5. 知识库检索无结果时，不得凭记忆引入未核实的字段、枚举或约束；无法确认的字段在交付说明中注明。
6. 模板写入后回读，用 `python3` 的 `json` 模块解析并核对资源、参数、输出与引用表达式；`aliyun_api` 工具可用时按技能流程执行 `ValidateTemplate`；工具不可用或云端不可达时，只完成离线校验并明确说明未做云端校验与部署。

## 资源关系与依赖

- `ALIYUN::DFS::FileSystem` 创建文件系统，必填 `ZoneId` 指定可用区；创建成功后可通过 `Fn::GetAtt` 获取输出属性 `FileSystemId`。
- `ALIYUN::DFS::AccessRule` 在权限组（Access Group）内创建访问规则，`Properties.AccessGroupId` 必填，取值为权限组的资源 ID（不是 `FileSystemId`）；输出属性为 `AccessRuleId`。
- 依赖链：文件系统 → 绑定该文件系统的权限组 → 引用权限组 ID 的访问规则。依据已核实的 schema，`AccessRule` 不含 `FileSystemId` 属性，它通过 `AccessGroupId` 关联权限组，而不是直接 `Ref` 文件系统实例；不要凭产品关系推断添加直接引用。权限组资源类型及其与文件系统的绑定字段（以及挂载点等资源）不在本页证据覆盖内；需要在模板中创建或绑定这些资源时，先查询 ROS 官方资源目录与 `GetResourceType` 确认资源类型名、必填属性及绑定字段，不得虚构属性或凭字段名/API/SDK 参数推断 ROS 层级。
- `ZoneId` 为可用区/库存相关属性：建议定义为 Parameter，部署前通过可用性查询确定实际值，不写死具体可用区。

## ALIYUN::DFS::FileSystem 属性约束

以下属性均位于该资源 `Properties` 下，本资源无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `ProtocolType` | string | 是 | 协议类型，仅支持 `HDFS`（AllowedValues: `["HDFS"]`） |
| `SpaceCapacity` | integer | 是 | 文件系统容量，单位 GiB，范围 1~10485760；实际存储数据量达到容量后无法继续写入 |
| `StorageType` | string | 是 | 存储介质类型：`STANDARD`（默认，标准型）、`PERFORMANCE`（性能型） |
| `ZoneId` | string | 是 | 可用区 ID |
| `DataRedundancyType` | string | 否 | 数据冗余模式：`LRS`（默认，本地冗余）、`ZRS`（同城冗余）；ZRS 的附加适用条件在摘要中截断，启用前以官方文档为准 |
| `Description` | string | 否 | 文件系统描述，长度上限 100 |
| `FileSystemName` | string | 否 | 名称长度 6~64，须全局唯一且不能为空；摘要文本截断，完整命名规则以官方文档为准 |
| `ThroughputMode` | string | 否 | 吞吐模式：`Standard`（默认，标准吞吐）、`Provisioned`（预置吞吐）；枚举为首字母大写 |
| `ProvisionedThroughputInMiBps` | integer | 条件必填 | 预置吞吐量，单位 MB/s，范围 1~5120；`ThroughputMode` 为 `Provisioned` 时必填 |
| `PartitionNumber` | integer | 否 | 预留参数，不用于实现业务能力 |
| `StorageSetName` | string | 否 | 预留参数，长度上限 100 |

输出：`Fn::GetAtt` 可取 `FileSystemId`。

参数化提示：四个必填属性均可经 `Ref` 引用对应参数（string 属性配 `String` 参数，`SpaceCapacity` 配 `Number` 参数）；经参数传入的最终值仍须满足属性的类型、枚举与范围约束（如 `SpaceCapacity` 须为 1~10485760 范围内的整数）。

## ALIYUN::DFS::AccessRule 属性约束

以下属性均位于该资源 `Properties` 下，本资源无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `AccessGroupId` | string | 是 | 所属权限组（Access Group）的资源 ID |
| `NetworkSegment` | string | 是 | 访问规则适用的网段，长度上限 100；具体格式约束以官方文档为准 |
| `RWAccessType` | string | 是 | 授权对象对文件系统的读写权限：`RDWR`（默认，读写）、`RDONLY`（只读） |
| `Description` | string | 否 | 访问规则描述 |
| `Priority` | number | 否 | 优先级，范围 1~100；同一授权对象匹配多条规则时生效规则与优先级有关，完整语义在摘要中截断，依赖前查官方文档 |

输出：`Fn::GetAtt` 可取 `AccessRuleId`。

## 条件约束与易错差异

- 条件必填：`ThroughputMode` 为 `Provisioned` 时，`ProvisionedThroughputInMiBps` 必填（1~5120，单位 MB/s）。
- `AccessRule.AccessGroupId` 是权限组 ID，不是 `FileSystemId`；不要把文件系统输出直接填入访问规则。
- 枚举大小写因字段而异且易错：`HDFS`；`STANDARD`/`PERFORMANCE`；`LRS`/`ZRS`；`Standard`/`Provisioned`；`RDWR`/`RDONLY`。必须逐字使用，不得混用或统一改写大小写。
- 单位与类型：`SpaceCapacity` 为 GiB（integer），`ProvisionedThroughputInMiBps` 为 MB/s（integer），`Priority` 为 number；integer 字段填数值，不要混淆 GiB 与 MB/s 单位。
- 必填属性即使服务侧存在默认值（如 `StorageType` 的 `STANDARD`、`RWAccessType` 的 `RDWR`），也必须在 `Properties` 中显式写入；默认值说明仅用于理解语义，不能作为省略必填属性的依据。`ThroughputMode`、`DataRedundancyType` 为可选，用户未要求时不写。
- `PartitionNumber`、`StorageSetName` 为预留参数，不要用来实现业务功能。
- 官方摘要中截断或不完整的语义（ZRS 适用条件、`FileSystemName` 命名细则、`Priority` 排序语义、`NetworkSegment` 格式）以官方文档为准，不得臆断补写。

## 模板生成通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID；不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符不构成任何命名建议。
- 引用规则（两个运算符的合法目标不同，须分别核对，不得合并为同一组目标）：
  - `Ref`：可以引用已声明的资源、已声明的参数或支持的 ROS 伪参数。
  - `Fn::GetAtt`：只能获取已声明资源的合法属性（如 `FileSystemId`、`AccessRuleId`）；不能把参数或伪参数作为被取属性的资源。
- 属性最小化：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `ThroughputMode`、`DataRedundancyType`）可介绍其启用条件，用户未要求时不写入模板。
- 用户明确指定的资源模式、版本、规格、引用目标与参数元数据须逐项落实并核对，即使等于服务默认值也显式写入；即使知识库示例采用另一种有效写法，也按用户约束输出。
- 每个资源显式给出 `Properties`。修改既有模板时，本文的资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；用户指定的命名及未授权改动部分必须保留。
- 参数元数据：`AssociationProperty`、`AssociationPropertyMetadata`、`Label` 位于 `Parameters` 下对应参数定义内，只按用户指定的字段与已核实值填写；DFS 参数的 `AssociationProperty` 取值不在本页证据覆盖内，不得编造，需要时用 `aliyun_doc_search(keywords="AssociationProperty DFS", category_id=28850)` 搜索 ROS 文档核实。
- 用户要求由调用方提供的参数不设置 `Default`；参数命名与引用目标以用户要求为准。
- 条件创建模式（通用，占位符）：用一个必填 `String` 选择参数加 `AllowedValues` 枚举环境；每个环境值定义一个独立条件（常见命名形如 `Use` + 首字母大写环境名），表达式为 `{"Fn::Equals": [{"Ref": "<选择参数>"}, "<环境值>"]}`；受控资源与其输出都挂同一 `Condition`，条件不满足时两者均不创建。条件部署细节见 ros-template.md。
- 场景选择不能推广为产品全局限制：某次任务只使用部分资源或属性，不代表产品不支持其他资源或属性；产品级约束以 schema 的枚举与范围为准。

## 典型场景示例（占位符，最短局部结构）

创建文件系统并为已有权限组配置访问规则、输出文件系统 ID 与访问规则 ID 的最短局部片段。全部逻辑 ID 与参数名均为占位符（`<...>`），实际模板必须逐字使用用户指定的名称，不得照抄示例名；仅列必填属性，可选属性按用户要求追加。`AccessGroupId` 引用调用方提供的已有权限组 ID；如需同栈新建权限组，先核实权限组资源 schema（见「资源关系与依赖」）。片段省略 `ROSTemplateFormatVersion`、`Description` 与 `Label` 等可选元数据，完整模板须按 ros-template.md / template-parameters.md 及用户要求补齐。

```json
{
  "Parameters": {
    "<SpaceCapacityParam>": { "Type": "Number" },
    "<StorageTypeParam>": { "Type": "String" },
    "<ZoneIdParam>": { "Type": "String" },
    "<AccessGroupIdParam>": { "Type": "String" },
    "<NetworkSegmentParam>": { "Type": "String" },
    "<RWAccessTypeParam>": { "Type": "String" }
  },
  "Resources": {
    "<FileSystemLogicalId>": {
      "Type": "ALIYUN::DFS::FileSystem",
      "Properties": {
        "ProtocolType": "HDFS",
        "SpaceCapacity": { "Ref": "<SpaceCapacityParam>" },
        "StorageType": { "Ref": "<StorageTypeParam>" },
        "ZoneId": { "Ref": "<ZoneIdParam>" }
      }
    },
    "<AccessRuleLogicalId>": {
      "Type": "ALIYUN::DFS::AccessRule",
      "Properties": {
        "AccessGroupId": { "Ref": "<AccessGroupIdParam>" },
        "NetworkSegment": { "Ref": "<NetworkSegmentParam>" },
        "RWAccessType": { "Ref": "<RWAccessTypeParam>" }
      }
    }
  },
  "Outputs": {
    "<FileSystemOutput>": { "Value": { "Fn::GetAtt": ["<FileSystemLogicalId>", "FileSystemId"] } },
    "<AccessRuleOutput>": { "Value": { "Fn::GetAtt": ["<AccessRuleLogicalId>", "AccessRuleId"] } }
  }
}
```

## 必要校验与未确认字段处理

交付前离线核对：

1. 模板 JSON 可解析，`ROSTemplateFormatVersion` 为 `2015-09-01`；资源 `Type` 拼写正确，每个资源显式给出 `Properties`。
2. 必填属性齐全；枚举、范围、长度与单位逐项合法；条件必填已触发（`ThroughputMode` 为 `Provisioned` 时 `ProvisionedThroughputInMiBps` 已提供且在 1~5120 范围内）。
3. `Ref` / `Fn::GetAtt` 目标逐项分别核对：`Ref` 引用已声明资源、参数或支持的伪参数；`Fn::GetAtt` 仅取已声明资源的合法属性（`FileSystemId`、`AccessRuleId`），输出属性属于对应资源。
4. 使用条件创建时，条件名与 `Conditions` 定义一致，受控资源与输出均挂对应 `Condition`；参数类型与属性类型匹配。
5. 用户指定的逻辑 ID、参数名、引用表达式与要求保留的内容逐字回读核对。

任务必需但本页未覆盖或未确认的字段（如权限组、挂载点资源，ZRS 适用条件，`Priority` 排序语义，`FileSystemName` 完整命名规则，`NetworkSegment` 格式细节），应查询 ROS 官方资源目录、`GetResourceType` 或对应官方文档；无法确认时如实说明，不引入未核实的参数值、产品范围、部署能力或云端执行结果。

## 官方来源

- ALIYUN::DFS::FileSystem：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82
- ALIYUN::DFS::AccessRule：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessrule#concept-41e995d

字段、必填性、枚举、范围与输出核对自上述文档的离线官方 GetResourceType 摘要；URL 仅记录出处。摘要截断处与未覆盖内容以官方原文或 `GetResourceType` schema 为准。