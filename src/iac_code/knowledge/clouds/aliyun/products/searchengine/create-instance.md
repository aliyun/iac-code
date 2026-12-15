# 新建搜索引擎实例（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接入口「同栈新建后引用」分支，只展开创建期决策；容量输入的归位、取值核实与定稿见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)，查询已有实例见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)，复用核对见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)，已建实例变更见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 何时采用

业务需要新的检索服务实例、由本 ROS 栈创建并管理其生命周期时声明本资源；复用适用性核对不通过时也改走本页，核对规则见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。资源定义与完整属性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)为准；以下判断依据官方 `GetResourceType` 属性摘要与官方文档，只覆盖已核实字段，其他部署模式的条件必选项按对应资源定义核对。创建前需备齐网络、凭证与容量三类输入：已核实属性全部必填，且都是资源 `Properties` 的直接子键（`Resources.<LogicalId>.Properties.<属性名>`），无嵌套配置对象。

## 外部输入与参数元数据

- 参数缺值校验由「未传参且无 `Default`」触发；`Required` 是前端展示元数据，仅在前端体现效果，并不影响参数验证（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方仅用文字说某参数「必填」或要求外部输入必须提供时，不要自动把该语义翻译成 `Required: true`；只有明确点名要写 `Required` 元数据或要求参数定义包含它时才写，且只作用于被点名参数。集合性「外部输入逐项引用无默认值的必填参数」只要求逐项绑定并省略 `Default`，不得扩展成逐参数 `Required`。资源属性必填同样不自动转化为该元数据。
- 调用方为某个资源属性指定专用参数时，该属性的 `Ref` 必须指向这个参数；不要再为同一属性另设参数，也不要把其他资源的同名输入或输出当成来源。回读时同时核对资源属性键、参数名、参数类型和下游引用。
- 参数类型按资源定义映射：`QrsNum`、`SearcherNum`、`SearcherDocSize` 为 integer，参数定义用 `Type: Number` 并保证传入整数；`ChargeType`、`Password`、`QrsSpec`、`SearcherSpec`、`UserName`、`VpcId`、`VSwitchId` 为 String。完整属性清单与新增约束仍以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)或 ROS `GetResourceType` 复核。
- 调用方限定「仅使用明确要求的字段」时，该约束逐层生效：模板顶层只保留 `ROSTemplateFormatVersion` 与按需的 `Parameters`、`Resources`、`Outputs`；`Description` 等可选顶层字段，以及未要求的 `Conditions`、`DependsOn`、`Metadata`、`Policies`，调用方未明确要求就不要写，可选字段仅在明确要求时按要求的值写入。
- 逐项回读资源属性键、`Ref` 目标、参数类型与模板各层键名；不要把资源类型名、输出属性名或另一个资源的同名字段当作绑定目标，发现调用方未要求的字段即删除。

## 网络依赖：复用已有还是同栈新建

- `VpcId`、`VSwitchId` 均必填，交换机必须属于 `VpcId` 指定的 VPC，两者不匹配会导致部署失败。
- 复用已有网络：VPC、交换机 ID 作为 String 参数传入即可，不要求在本模板声明网络资源；适合网络已由其他栈或控制台统一管理的环境。
- 同栈新建网络：在模板中声明 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 并用 `Ref` 引用其逻辑 ID（网络资源定义查 ROS 资源目录或 `GetResourceType`），实例资源随之建立对网络资源的依赖，按依赖顺序创建；适合网络与实例一体交付的环境。

## 实例账号与口令

- `UserName`：字母开头，可含大小写字母、数字、下划线，长度 1–30。
- `Password`：仅小写字母和数字，长度 6–8 位，比常见 ECS 等产品的密码规则更严；勿套用其他产品的密码复杂度规则，两者约束勿混用。
- 口令由调用方提供，经无默认值的 String 参数传入并设置 `NoEcho: true`，避免在栈事件与控制台回显；不要把明文密码写进模板或输出。局部片段：

```json
"SearchPassword": { "Type": "String", "NoEcho": true }
```

## 计费方式

`ChargeType`（String，必填）只表达后付费：[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)属性表把有效值写作 `Postpay`（后付费/按量付费），示例输入使用 `POSTPAY`；ROS `GetResourceType` 的 `AllowedValues` 给出完整校验集合 `PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`。属性表与示例各只展示一个常见写法，不是完整取值集合；调用方未限定取值时，创建输入按官方示例使用 `POSTPAY`。

参数层 `AllowedValues` 按调用方要求取舍：已指定取值集合时按其指定值写；明确要求覆盖「官方定义的完整枚举」「完整枚举」或「按官方定义」时，先按调用方点名的资料来源核对，未点名来源就取资源 schema 的完整 `AllowedValues` 列表，逐项覆盖、不要裁剪成文档示例的单值；要求按 ASCII 升序排列时按码点排序，大写字母排在小写字母前，本属性排序结果为 `POST`、`POSTPAY`、`PayAsYouGo`、`PayOnDemand`、`PostPaid`、`PostPay`、`Postpaid`、`Postpay`。未要求取值限制或完整枚举时，不要自行从文档正文或 schema 推断参数校验白名单。预付费类取值（如 `PREPAY`）不在已核实取值集合内，确需预付费先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)确认。

## 容量输入：先归位再定稿

`QrsNum`、`QrsSpec`、`SearcherNum`、`SearcherSpec`、`SearcherDocSize` 五项均必填且不可更新，属于创建期输入。字段职责归位、业务负载与取值来源核实、参数绑定回读和提交创建前的定稿条件见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。

## 更新与版本边界

- 上述十项属性在[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)中全部必填且不允许更新，容量、规格与网络应在创建期定稿；容量定稿流程见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)，更新后果核实与迁移路径见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。
- 「向量检索版/召回引擎版」是版本描述，已核实 schema 中没有版本选择属性；需要把版本或规格落实到配置时，先在官方 schema 中找到对应属性再写入，不得发明不存在的字段。

## 输出与衔接

可用输出属性（`Fn::GetAtt` 合法目标）：`Endpoint`（实例连接地址）、`InstanceId`（实例 ID）。局部表达式：

```json
{ "Fn::GetAtt": ["<InstanceLogicalId>", "Endpoint"] }
```

`<InstanceLogicalId>` 必须是已声明的 `ALIYUN::SearchEngine::Instance` 资源；同栈下游直接引用本资源输出，是否另需查询数据源按[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)三分支判断，跨栈接入见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
