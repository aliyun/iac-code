# 新建搜索引擎实例（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只展开创建期的网络接入、账号口令、参数元数据、计费取值与输出衔接；必填属性清单与类型以入口为准，不在此重复。仅入口点名的扩展问题才读本页；常规必填属性、外部参数绑定与输出引用以入口为准，口令等敏感参数的 `NoEcho` 处理见本页「实例账号与口令」。

## 何时采用

由本 ROS 栈创建并管理实例生命周期时声明本资源；复用适用性核对不通过时也改走新建，规则见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。标准创建按入口十项必填属性补齐；完整属性、可运行示例与其他部署模式的条件必选项（仅任务涉及该模式时）查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)。创建前需备齐网络、凭证与容量三类输入；创建失败后的条件分诊与处置边界见[实例创建失败分诊](knowledge://clouds/aliyun/products/searchengine/create-instance-failure-triage.md)。

## 外部输入与参数元数据

- 参数缺值校验由「未传参且无 `Default`」触发；`Required` 只是前端展示元数据，并不影响参数验证（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。资源属性必填不自动转化为参数级 `Required`：把外部输入称为「必填参数」是要求以无 `Default` 的参数供值，必填性由缺省即报错保证，不是写 `Required: true` 的理由。`Required`、`Description`、`AssociationProperty`/`AssociationPropertyMetadata` 等参数元数据均为可选，按模板输入设计决定是否写入，不因资源属性必填而默认添加。
- **调用方点名的元数据优先于本页默认建议**：调用方逐项指定的参数元数据（`NoEcho`、`AllowedValues`、`AssociationProperty`/`AssociationPropertyMetadata`、`Description` 等）照写并逐项回读，不因本页「可选」「非敏感参数不必加」而省略；点名只覆盖被点名的参数与字段，未点名的参数仍按模板输入设计决定，不默认添加。
- **取值限制只写已核实值**：调用方要求限定某参数取值时，在该参数定义内用 `AllowedValues` 表达（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。本产品已核实可写的是 `ChargeType` 的后付费写法（见下「计费方式」）与数据源 `RefreshOptions` 的 `Always`/`Never`（见[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)）；`QrsSpec`/`SearcherSpec` 的规格枚举、`SearcherDocSize` 的单位与范围未核实，不得自造白名单，先按[资源资料核对与未核实项处理](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)查证。调用方未要求限制时不自行添加 `AllowedValues`：「已核实可写」只回答限定取值时能写哪些值，不是添加限制的理由；资源属性仅有单一已核实取值（如 `ChargeType` 属性表仅列 `Postpay`）同样不构成限制输入的理由，把该单值抄成参数白名单既加了未点名的元数据，也会误拒「计费方式」所列 schema 同义写法。
- 专用参数已供给某属性时，`Ref` 只指向该参数，不再为同一属性另设参数；不要把其他资源的同名输入或输出当成绑定来源。
- 参数类型按资源定义映射：integer 属性用 `Type: Number` 并保证传入整数，不要按参数名猜测类型。
- 回读时同时核对资源声明键、属性键、`Ref` 目标、参数名与参数类型；`Qrs*` 与 `Searcher*` 字段名同形，容易交叉错绑，不要按出现顺序信任绑定，也不要把资源类型名或输出属性名当作绑定目标。

## 网络依赖：复用已有还是同栈新建

- 复用已有网络：VPC、交换机 ID 作为 String 参数传入即可，本模板不声明网络资源；适合网络由其他栈或控制台统一管理的环境。
- 同栈新建网络：声明 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 并用 `Ref` 引用其逻辑 ID（网络资源定义查 ROS 资源目录或 `GetResourceType`），实例资源随之依赖网络资源并按依赖顺序创建；适合网络与实例一体交付的环境。
- 两种方式都要求交换机属于 `VpcId` 指定的 VPC，不匹配会导致部署失败。

## 实例账号与口令

- `UserName`：字母开头，可含大小写字母、数字、下划线，长度 1–30。
- `Password`：仅小写字母和数字，长度 6–8 位，比常见 ECS 等产品的密码规则更严；勿套用其他产品的密码复杂度规则。
- 口令由调用方提供，经无默认值的 String 参数传入并设 `NoEcho: true`，避免在栈事件与控制台回显；不要把明文口令写进模板或输出。敏感参数按需使用 `NoEcho`，非敏感参数不必加；调用方点名要求某参数（含 Json 类型输入）开启 `NoEcho` 时照写，点名要求优先于本默认建议。局部片段：

```json
"SearchPassword": { "Type": "String", "NoEcho": true }
```

## 计费方式

入口已给创建期简判：常规创建取值用 `Postpay`，无需为该字段联网复核；本页只在该写法被拒、调用方指定其他后付费写法或需核对同义写法时展开 schema 取值。[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)属性表仅列 `Postpay`（后付费/按量付费），schema 描述写作 `POSTPAY`；ROS `GetResourceType` 的 `AllowedValues` 给出：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`。这些写法均为同一后付费模式，不是其他计费模式。取值被拒时先按官方文档与 `GetResourceType` 核对当前资源类型允许的写法，不逐值试错；`PREPAY` 等预付费写法不在官方取值中，不要按其他产品补值。调用方采购/预算要求非按量付费时属新建适用性冲突，不是写法问题：按[非按量付费新建闸门](knowledge://clouds/aliyun/products/searchengine/new-instance-billing-gate.md)在创建前暂停并核实产品侧购买方式，不擅自改用后付费交付，也不在上述写法中找预付费值。

既有实例改计费的处理路径与双实例并行成本见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 容量输入

`QrsNum`、`QrsSpec`、`SearcherNum`、`SearcherSpec`、`SearcherDocSize` 是创建期输入：调用方已给定取值时直接绑定并回读；需要自行决定数值时才读[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。建成后调整见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 输出与衔接

可用输出为 `Endpoint`（连接地址）与 `InstanceId`（实例 ID），经 `Fn::GetAtt` 从本资源读取。局部表达式：

```json
{ "Fn::GetAtt": ["<InstanceLogicalId>", "Endpoint"] }
```

按开关参数决定是否交付时，实例资源与引用其输出的输出项挂同一 `Condition`，避免未创建时取属性失败。同栈下游直接引用本资源输出；是否另需查询数据源按[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)三分支判断，跨栈接入的绑定与输出见入口，报错定位见[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
