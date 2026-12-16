# 新建搜索引擎实例（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只展开创建期的网络接入、账号口令、参数元数据、计费取值与输出衔接；必填属性清单与类型以入口为准，不在此重复。仅入口点名的扩展问题才读本页；常规必填属性、外部参数绑定与输出引用以入口为准，口令等敏感参数的 `NoEcho` 处理见本页「实例账号与口令」。

## 何时采用

由本 ROS 栈创建并管理实例生命周期时声明本资源；复用适用性核对不通过时也改走新建，规则见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。本页已核实字段足够成稿，官方链接只记录出处；完整属性、可运行示例与其他部署模式的条件必选项查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)。创建前需备齐网络、凭证与容量三类输入。

## 外部输入与参数元数据

- 参数缺值校验由「未传参且无 `Default`」触发；`Required` 只是前端展示元数据，并不影响参数验证（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方仅用文字说某参数「必填」或要求外部输入必须提供时，不要自动翻译成 `Required: true`；只有调用方明确写出 `Required` 键名才算点名，且只作用于被点名参数。资源属性必填同样不转化为该元数据。
- 专用参数「只 `Ref` 该参数、不另设参数」的简判见[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)「参数绑定与条件化」；另不要把其他资源的同名输入或输出当成绑定来源。
- 参数类型按资源定义映射：integer 属性用 `Type: Number` 并保证传入整数，不要按参数名猜测类型。
- 资源逻辑 ID 用调用方点名的名称，不用资源类型名替代，参数名与 `Fn::GetAtt` 目标随之对齐。回读时同时核对资源属性键、`Ref` 目标、参数名与参数类型；`Qrs*` 与 `Searcher*` 字段名同形，容易交叉错绑，不要按出现顺序信任绑定，也不要把资源类型名或输出属性名当作绑定目标。

## 网络依赖：复用已有还是同栈新建

- 复用已有网络：VPC、交换机 ID 作为 String 参数传入即可，本模板不声明网络资源；适合网络由其他栈或控制台统一管理的环境。
- 同栈新建网络：声明 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 并用 `Ref` 引用其逻辑 ID（网络资源定义查 ROS 资源目录或 `GetResourceType`），实例资源随之依赖网络资源并按依赖顺序创建；适合网络与实例一体交付的环境。
- 两种方式都要求交换机属于 `VpcId` 指定的 VPC，不匹配会导致部署失败。

## 实例账号与口令

- `UserName`：字母开头，可含大小写字母、数字、下划线，长度 1–30。
- `Password`：仅小写字母和数字，长度 6–8 位，比常见 ECS 等产品的密码规则更严；勿套用其他产品的密码复杂度规则。
- 口令由调用方提供，经无默认值的 String 参数传入并设 `NoEcho: true`，避免在栈事件与控制台回显；不要把明文口令写进模板或输出。`NoEcho` 只加在口令等敏感参数与调用方点名的参数上，其余参数不加。局部片段：

```json
"SearchPassword": { "Type": "String", "NoEcho": true }
```

## 计费方式

入口已给创建期简判；本页只展开调用方点名完整枚举或排序时的 schema 集合。[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)属性表仅列 `Postpay`（后付费/按量付费），schema 描述写作 `POSTPAY`；ROS `GetResourceType` 的 `AllowedValues` 完整集合（已核实，即官方完整定义）：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`。这些写法均为同一后付费模式，不是其他计费模式。调用方要求「覆盖官方定义的完整枚举」时逐项写入此集合、不裁剪为单值；该集合已核实，可直接引用。

参数层 `AllowedValues` 仅在调用方要求时写：已指定集合按其值；要求 ASCII 升序时按码点逐字符排序（大小写敏感、短前缀在前），本属性升序结果为 `POST`、`POSTPAY`、`PayAsYouGo`、`PayOnDemand`、`PostPaid`、`PostPay`、`Postpaid`、`Postpay`，可直接引用。未要求时不自行从正文或 schema 推断白名单；`PREPAY` 等预付费写法不在官方取值中，不要按其他产品补值。

既有实例改计费的处理路径与双实例并行成本见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 容量输入

`QrsNum`、`QrsSpec`、`SearcherNum`、`SearcherSpec`、`SearcherDocSize` 是创建期输入：调用方已给定取值时直接绑定并回读；需要自行决定数值时才读[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。建成后调整见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 输出与衔接

可用输出为 `Endpoint`（连接地址）与 `InstanceId`（实例 ID），经 `Fn::GetAtt` 从本资源读取。局部表达式：

```json
{ "Fn::GetAtt": ["<InstanceLogicalId>", "Endpoint"] }
```

按开关参数决定是否交付时，`Conditions` 用 `Fn::Equals` 比较参数引用与字面量（操作数顺序按调用方要求，常见为参数引用在前），实例资源与引用其输出的输出项挂同一 `Condition`，避免未创建时取属性失败。同栈下游直接引用本资源输出；是否另需查询数据源按[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)三分支判断，跨栈接入的绑定与输出见入口，报错定位见[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
