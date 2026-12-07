# 物联网平台 IoT（ALIYUN::IOT）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/iot/iot.md`。

## 适用范围

- 适用于为阿里云物联网平台 IoT 生成或修改原生 ROS 模板（JSON/YAML），覆盖 `ALIYUN::IOT::Device`（注册设备）与 `ALIYUN::IOT::Rule`（数据转发规则）。
- 字段依据离线提供的官方 GetResourceType 属性摘要与官方资源文档核实（见「官方来源」）；摘要截断处已标注。未覆盖字段、嵌套结构与版本差异，应在生成时查询目标官方 schema，仍无法确认时在交付中说明，不得臆测或凭记忆补写属性名、枚举与必填性。
- 其他 IOT 资源类型本页未覆盖，使用时查询官方 schema；本页资源约束仅适用于上述两种资源，修改既有模板时不据此删除非目标资源。
- 本页仅支撑模板生成与离线校验（JSON 可解析、ROS 语法正确、资源依赖引用可解析），不证明云端库存、权限、部署结果或运行时健康。

## 导航与查询顺序

- 生成模板前必读共享最佳实践：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（资源引用、DependsOn、常用函数、条件部署、Outputs）。
- 参数规范（AssociationProperty、Label、分组）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品导航：[index.md](knowledge://clouds/aliyun/products/index.md)。
- 字段查询顺序：本页已核实字段 → `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`（或 API 元数据工具 `aliyun_api_doc`）→ `aliyun_doc_search`（ROS 传 `category_id=28850`）→ 官方帮助文档 URL。
- 工具可用性与故障处理：先确认当前环境是否提供 `aliyun_api` / `aliyun_api_doc` / `aliyun_doc_search` 等工具。工具在环境中不存在时不要尝试调用或重试，直接使用本页离线知识，在线校验按「必要校验」的离线替代执行，并如实声明未核实字段与未执行的在线校验。工具存在但 GetResourceType 元数据暂不可用时，短暂等待后原样重试一次；仍失败则如实报告临时故障，不得断定 API 或资源不受支持。文档搜索/抓取出现域名解析等网络错误（如 `[Errno -3] Temporary failure in name resolution`）属离线环境网络限制，不是参数错误，不要反复重试同一在线查询，改用本页离线知识并声明未核实字段。

## 资源关系与依赖

依赖链：已有产品（`ProductKey`）→ 设备（`ALIYUN::IOT::Device`）→ 规则（`ALIYUN::IOT::Rule`）。规则依赖已注册设备及其所属产品。

- Device 将设备注册到已有产品之下：`Properties.ProductKey` 必填，指向已存在的产品，由调用方参数提供或引用模板中已声明的产品资源。这两个资源类型均不创建产品，产品须预先存在；产品创建资源的 schema 本页未覆盖，需要时查询官方 GetResourceType。
- Rule 处理指定产品或设备 Topic 上报的数据：
  - `Properties.ProductKey` 指定规则适用的产品，应与目标设备的产品一致，可写 `{"Fn::GetAtt": ["<设备逻辑ID>", "ProductKey"]}`（`ProductKey` 是 Device 的输出属性），同时建立对设备的隐式依赖；
  - `Properties.ShortTopic` 语法为 `${deviceName}/topicShortName`，`${deviceName}` 为设备名，可引用设备资源的 `DeviceName` 输出属性拼接（见典型场景）。
- 同模板编排时先声明 Device 再声明 Rule，用 `Ref` / `Fn::GetAtt` 引用设备输出建立隐式依赖，保证先注册设备、再创建规则；隐式依赖无法表达的顺序关系用 `DependsOn` 声明。不要硬编码运行期才确定的设备名。
- 涉及非公共实例时，Device 与 Rule 的 `IotInstanceId` 应指向同一实例（官方条件描述有截断，使用前核实）。
- `StartRule` 为 true 时，规则必须至少包含一个正常数据转发的 `RuleAction`。

## ALIYUN::IOT::Device 字段与输出

输入字段均位于资源的 `Properties` 下（完整路径 `Resources.<逻辑ID>.Properties.X`）：

| 属性路径 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| Properties.ProductKey | string | 必填 | 设备所属产品的标识 |
| Properties.DeviceName | string | 可选 | 4–32 个字符，可含字母、数字、连字符（-）、下划线（_）等；完整字符集以官方文档为准（摘要截断） |
| Properties.Nickname | string | 可选 | 设备别名，4–64 个字符，可含字母、数字、下划线（_） |
| Properties.IotInstanceId | string | 可选（条件必填） | 实例 ID 可在控制台概览页查看；实例有 ID 时须填写，公共实例可省略（完整条件有截断，以官方文档为准） |
| Properties.DevEui | string | 条件必填 | LoRaWAN 设备的 DevEUI；创建 LoRaWAN 设备时必填 |
| Properties.PinCode | string | 可选 | LoRaWAN 设备的 PIN 码，用于校验 DevEUI；官方描述提到创建 LoRaWAN 设备时需设置 LoraNodeType（取值描述截断，且该属性未在摘要中覆盖，使用前查询官方 schema） |

可用输出属性（`Fn::GetAtt` 的合法目标）：`DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`。

- 常用输出：`IotId`、`DeviceName`、`ProductKey`。
- 大小写易错点：输入属性为 `Nickname`，输出属性为 `NickName`（N 大写）；`Fn::GetAtt` 必须使用输出清单中的 `NickName`。
- `DeviceSecret` 为敏感设备凭据，避免在 Outputs 中不必要地暴露。

## ALIYUN::IOT::Rule 字段与输出

输入字段均位于资源的 `Properties` 下：

| 属性路径 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| Properties.Name | string | 必填 | 规则名称，1–30 个字符，可含字母、数字、下划线（_）等；完整字符集以官方文档为准（摘要截断） |
| Properties.DataType | string | 可选 | 枚举：`BINARY`、`JSON`；应与待处理设备数据的格式一致 |
| Properties.ProductKey | string | 可选 | 规则适用产品的 ProductKey |
| Properties.IotInstanceId | string | 可选（条件必填） | 公共实例可不传；自购（有 ID）实例必填（完整条件有截断） |
| Properties.ShortTopic | string | 可选 | 规则应用的 Topic，语法 `${deviceName}/topicShortName` |
| Properties.TopicType | integer | 可选 | 0：基础通信 Topic 或物模型（TSL）通信 Topic；1：自定义 Topic；2 的含义摘要截断，使用前核实官方文档 |
| Properties.Select | string | 可选 | SQL SELECT 语句；字段写法遵循官方 SQL 表达式说明（摘要截断） |
| Properties.Where | string | 可选 | 触发规则的 SQL 条件；字段写法遵循官方 SQL 表达式说明（摘要截断） |
| Properties.RuleAction | list | 可选（条件必填） | 转发动作列表，设置时长度 1–10（Min 1 / Max 10）；StartRule=true 时至少需一项正常数据转发动作。列表项内部结构未在离线摘要中给出，使用前必须查询官方 schema，不得凭 API/SDK 参数推断 ROS 层级 |
| Properties.StartRule | boolean | 可选 | 是否启动规则；启动要求至少一个正常数据转发的 RuleAction（条件描述有截断） |
| Properties.RuleDesc | string | 可选 | 规则描述，不超过 100 个字符，每个中文符号占 1 个字符 |
| Properties.ResourceGroupId | string | 可选 | 规则所属资源组 ID，可在资源管理控制台查看 |

可用输出属性（`Fn::GetAtt` 的合法目标）：`ActionId`、`RuleId`。

仅 `Name` 即满足该资源的 ROS schema 必填约束；`Select`、`RuleAction` 等均为可选，是否写入取决于用户要求与运行完整性，不主动补齐。

## 引用、命名与属性填充通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符不得替代用户命名。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`，具体清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性（以本页各资源输出清单为准）；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并混用。
- 需要资源的具体输出（如设备的 `IotId`）时用 `Fn::GetAtt`；引用调用方提供的值时用 `Ref` 引用已声明参数。
- 生成或修改业务模板时，仅声明用户要求的资源与输出，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值，也不因本页典型场景示例额外添加资源或输出；常用可选能力（如 `DataType`、`StartRule`、`ResourceGroupId`）仅在用户要求或满足本页启用条件时写入。
- 用户明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户明确给出的结构、引用表达式、输出与元数据以用户约束为准，共享最佳实践（如 Outputs 定义 Label、参数添加 AssociationProperty）仅在用户未限制时适用。
- 参数元数据（`AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数的定义内，不属于资源 `Properties`；用户明确指定时只写指定字段和值，未指定时按共享参数规范处理，不擅自添加。
- 嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 条件化部署：`Conditions` 中可用 `Fn::Equals` 比较 `{"Ref": "<参数名>"}` 与给定值；资源与 `Outputs` 可通过 `Condition` 绑定同一条件名。
- 保留用户指定的命名与未授权改动的部分；修改既有模板时只调整任务涉及的资源，不删除既有非目标资源。
- 任务必需但本页未确认的字段，查询目标官方 schema；无法确认时如实说明，不写入未验证的参数值。

## 典型场景：注册设备后创建规则处理其上报数据

先在已有产品下注册设备，再创建规则处理该设备上报的数据。以下为最短局部结构示例（占位符仅示意结构，不是实际逻辑 ID，交付时替换为用户指定或已声明的名称；不是完整模板答案）：

```json
{
  "Resources": {
    "<设备逻辑ID>": {
      "Type": "ALIYUN::IOT::Device",
      "Properties": {
        "ProductKey": { "Ref": "<产品Key参数名>" }
      }
    },
    "<规则逻辑ID>": {
      "Type": "ALIYUN::IOT::Rule",
      "Properties": {
        "Name": { "Ref": "<规则名参数名>" },
        "ProductKey": { "Fn::GetAtt": ["<设备逻辑ID>", "ProductKey"] },
        "ShortTopic": { "Fn::Join": ["/", [{ "Fn::GetAtt": ["<设备逻辑ID>", "DeviceName"] }, "<topicShortName>"]] }
      }
    }
  }
}
```

- `<设备逻辑ID>` 为同模板已声明的 Device 资源；`<产品Key参数名>`、`<规则名参数名>` 为已声明的 String 参数，产品 Key 指向已存在的产品。上述引用自动建立 Rule 对 Device 的隐式依赖，创建顺序由 ROS 依赖解析保证。
- 字符串拼接可用 `Fn::Join` 或带替换映射的 `Fn::Sub`。`${deviceName}` 是 IoT Topic 语法占位符，不是 ROS 变量或伪参数：作为字面量保留时不要放进 `Fn::Sub`；在 `Fn::Sub` 中需保留字面量用 `${!deviceName}`；拼接实际设备名时显式提供设备名。
- 示例仅说明依赖引用；场景中的 Device 仅在用户要求注册设备或需要其输出时声明，用户只要求规则时不要因本示例额外添加 Device 资源或输出。要让规则真正处理/转发数据，还需按用户要求与官方 schema 配置 SQL（`Select`/`Where`）与转发动作（`RuleAction`，列表项字段需查询官方 schema）；仅在存在至少一个正常转发动作时设置 `StartRule=true`。
- 完整模板需含 `ROSTemplateFormatVersion`（取值 `"2015-09-01"`）。
- 可验证输出：模板 JSON 可解析、通过 ROS 语法校验，且资源依赖引用可解析（每个 `Ref` / `Fn::GetAtt` 目标均已声明、属性名在对应资源输出清单内）；不宣称云端部署结果。

## 易错差异与条件约束

- 大小写差异：Device 输入属性为 `Properties.Nickname`，输出属性为 `NickName`；`Fn::GetAtt` 必须使用输出属性名。
- 名称约束不同：`Rule.Name` 必填且 1–30 字符；`Device.DeviceName` 可选且 4–32 字符，不要混用。
- 规则的数据源主题属性是 `ShortTopic`；不要凭记忆或 API/SDK 参数名写入未核实的近似属性（如 `Topic`）。
- `IotInstanceId` 为条件必填（公共实例可省略），不要当作无条件必填或一律省略；非公共实例场景注意设备/规则同实例一致性（条件截断处先核实）。
- `DataType` 仅接受 `BINARY` / `JSON`；`TopicType` 为 integer 而非字符串。
- `DevEui` 在创建 LoRaWAN 设备时必填；`PinCode` 与 `LoraNodeType` 配合使用（取值截断，先查官方 schema）。
- 区分「ROS schema 必填」与「运行完整性」：仅 `Name` 的 Rule 可通过语法校验，但实际转发数据需按用户要求配置 SQL、Topic 与 `RuleAction`；`RuleAction` 在 schema 层面可选，`StartRule=true` 时条件必填。
- `RuleAction` 列表项、`Select` / `Where` 的完整写法未在离线摘要中给出：先查官方 schema 再写，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 必要校验

1. 写入后回读文件，确认 JSON 可解析，逐项核对用户指定的逻辑 ID、参数名、`Ref` / `Fn::GetAtt` 表达式与输出逐字保留。
2. 必填与条件必填齐备：`Device.ProductKey`、`Rule.Name`；LoRaWAN 设备 → `DevEui`；实例有 ID → `IotInstanceId`；`StartRule=true` → 至少一个正常转发 `RuleAction`。
3. 枚举与范围：`DataType` ∈ {BINARY, JSON}；`RuleAction` 长度 1–10；`Name` 1–30 字符；`DeviceName` 4–32 字符；`Nickname` 4–64 字符；`RuleDesc` ≤ 100 字符。
4. 引用可解析性：每个 `Ref` 目标为已声明资源 / 参数 / 伪参数；每个 `Fn::GetAtt` 首元素为已声明资源逻辑 ID，第二元素在该资源官方输出属性清单内。
5. ROS 语法校验：`aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": "<模板文件路径>"})`；TemplateURL 支持当前工作目录内本地文件路径。校验失败 → 分析错误 → 查 GetResourceType schema → 修复重试，最多 5 轮。
6. 校验工具临时不可用按「导航与查询顺序」的重试规则处理；环境中无 `aliyun_api` 等在线工具时不重试，改为离线校验：回读并解析 JSON，逐项核对必填/条件必填、枚举与范围、`Ref` / `Fn::GetAtt` 引用可解析性，并在交付中声明 `ValidateTemplate` 未执行、仅完成离线校验。未实际执行校验不得宣称已通过。
7. 范围声明：模板生成与离线校验通过仅证明语法与引用可解析，不代表库存、权限、部署或运行时健康已验证。

## 官方来源

- ALIYUN::IOT::Device：https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454
- ALIYUN::IOT::Rule：https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055
- 字段约束来自离线提供的 GetResourceType 属性摘要（物联网平台 ROS 资源目录）；Name/DeviceName 完整字符集、IotInstanceId 完整条件、TopicType=2 含义、StartRule 完整条件、RuleAction 列表项字段、LoraNodeType 取值等存在截断或未覆盖，依赖前查询官方 GetResourceType schema 或帮助文档，使用前以官方最新文档核实。本页不记录未验证的参数值或云端部署结果。
