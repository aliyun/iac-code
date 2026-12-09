# 编排依赖、条件创建与 schema 查询

产品入口：[智能计算灵骏（EFLO）](knowledge://clouds/aliyun/products/eflo/eflo.md)。资源字段约束见[创建灵骏集群与网络规划](knowledge://clouds/aliyun/products/eflo/cluster.md)与[购买与配置灵骏连接（VCC）](knowledge://clouds/aliyun/products/eflo/vcc.md)。

## 资源依赖怎么定

- Cluster 与 Vcc 可引用同一个既有 VPD，二者之间没有必然的创建依赖；`VpcId`、`VSwitchId`、`ZoneId` 等均为已有资源标识，由调用方参数提供或引用模板内已声明资源（各资源的前置资源标识与必填性以 [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 核对）。
- 属性中用 `Ref` / `Fn::GetAtt` 引用其他资源即形成隐式依赖；仅当确有创建顺序要求且无属性引用时才显式写 `DependsOn`（值为目标资源逻辑 ID），不要给相互独立的资源凭空添加依赖。例如集群与连接经 `Ref` 共用同一 VPD 参数时彼此无隐式依赖；业务确需先建集群再配连接且无属性引用，才在连接资源上加指向集群逻辑 ID 的 `DependsOn`。

## 引用与属性填写

- 模板为 ROS 原生 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`，顶层结构符合 ROS 模板语法；交付前确认 JSON 可解析并回读。
- 每个资源显式写出 `Properties`。map 类属性（如 Cluster 的 `InitialNodeGroup`）可经 `Type` 为 `Json` 的参数整体 `Ref` 传入；`Bandwidth` 等整数属性对应 `Number` 类型参数。
- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准），不得引用未声明目标；引用参数返回参数值，引用资源的返回值语义以该资源官方定义为准。
- `Fn::GetAtt` 只能取已声明资源官方列出的输出属性（例如 Cluster 的 `ClusterId`、Vcc 的 `VccId`、Vpd 的 `VpdId`），完整输出清单以各资源官方定义为准（如 [ALIYUN::Eflo::Vpd](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eflo-vpd)）；不能把参数或伪参数作为被取属性的资源；`Ref` 与 `Fn::GetAtt` 的合法目标集合不同，不得混用或合并。
- 按需声明资源与属性：只声明业务需要的资源与输出，必填与条件必填属性不可省略，可选属性与默认值不主动补齐；业务选定的资源模式、版本、规格与取值应显式写入对应 ROS 属性，即使等于服务默认值，避免依赖隐式默认。可选能力（如 `AccessCouldService`、`BgpAsn`、`Tags`）按业务需要决定是否写入。
- 修改既有模板时逐项保留既有逻辑 ID、参数名、输出名与引用表达式，不改名、不加后缀、不用示例名称替代；未要求改动的内容原样保留。参数元数据 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，不在资源 `Properties` 中，按需填写、不主动添加。

## 条件创建

按开关参数选择是否创建资源时：`Conditions` 用 `Fn::Equals`，第一个操作数 `Ref` 开关参数，第二个为期望值，即 `{"Fn::Equals": [{"Ref": "<开关参数>"}, "<期望值>"]}`；开关参数可用 `AllowedValues` 约束取值，取值与顺序按业务约定依序保留。需要为开关参数的每个取值声明条件时逐项写全；条件允许未被任何资源或输出引用，不必为使其被引用而删减。资源与对应输出均绑定同一 `Condition`；条件为假时资源不创建、输出不产生。

## 易错边界

- 修改既有模板时不得据本知识库删除既有非目标资源；场景性选择（如某次只用部分资源、连接只取某个枚举值）不能推广为产品全局限制。
- 官方属性拼写以 schema 为准，不要按直觉“纠正”（如 `NimizVSwitches`、`AccessCouldService`，见对应专题）。

## 字段核对：工具选择、查询顺序与重试

1. 查询顺序：先读产品入口与对应专题，直接使用已核实的字段、约束与资源关系；未覆盖或存疑的字段（嵌套键名、枚举、输出属性、版本差异）再查 ROS `GetResourceType`（API 版本 2019-09-10，参数 `ResourceType`）核对官方 schema（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）；资源类型名与资源目录入口见 [ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)。
2. 工具选择按问题类型区分：ROS 属性层级、必填性、枚举与输出以 `GetResourceType` 为准——环境提供 `aliyun_api` 时经 `product="ros"`、`action="GetResourceType"` 调用，仅提供文档/元数据工具时经 `aliyun_api_doc` 查询 `ROS/GetResourceType`。产品 API 的行为与计费语义（如下单、配置、退款）经 `aliyun_api_doc` 查对应产品 API（如 `eflo/CreateVcc`）；产品指南与操作文档用 `aliyun_doc_search` 定位官方页面，搜索结果只是线索，结论以官方页面原文为准。不得凭字段名或 API/SDK 参数推断 ROS 属性层级与必填性。
3. 先分类错误再决定重试：报“输入无效 / input is invalid”属于调用参数问题，不是瞬时故障——先核对 product、action、version（ROS 为 `2019-09-10`）与参数（`GetResourceType` 必须携带 `ResourceType`＝目标资源类型名），修正后再调用；不要原样重试，也不要为绕过报错而删掉必需参数。
4. 瞬时失败处置：API 元数据暂不可用或文档搜索出现网络/DNS 错误时，短暂等待后对同一调用重试一次，重试须原样保留全部参数（含 `ResourceType`），缺参数的重试即使成功也核对不了目标资源的 schema；仍失败则如实报告临时失败，不得当作“API 不支持”，也不得凭记忆臆造 schema。可继续使用离线知识，但未确认字段须显式说明。
5. 离线快照与实时官方 schema 冲突或有截断时，以实时官方 schema 为准；无法确认的字段在交付说明中标注，不臆造参数值或部署能力。
