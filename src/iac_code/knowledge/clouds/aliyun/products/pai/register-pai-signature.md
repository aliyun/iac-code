# 注册 PAI 业务签名

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`ALIYUN::PAIPlugin::Signature` 用于注册签名（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)）。适合团队决定由资源栈提交并留存业务签名注册结果，并把签名 ID、申请说明或审阅建议暴露给下游引用的场景。它不是 DSW 实例、工作空间或模型部署资源的替代；建模、训练与部署能力选型见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。

## 何时采用

- 业务要求由资源栈注册业务签名时使用该资源；调用方已点名该 ROS 类型时，按点名映射交付，不为场景开场白追加其他产品资源及其输入参数。
- 签名名称或申请说明尚未定稿时，先完成业务定稿再创建资源，不要先用占位名称创建。
- 仅需读取已有签名信息时，不要把创建资源当只读查询工具。官方摘录未给出对应的 PAIPlugin 签名数据源；是否另有只读资源以官方 ROS 资源目录与产品文档为准，未确认时保持未知。

## 创建前必须定稿

官方属性表对输入的标注是本页核心设计约束（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)）。`Name` 与 `Description` 的必填性、允许更新标注以及下文的 `Fn::GetAtt` 输出集合均已对照该官方资源页核实，可直接作为 schema 依据；判断“是否还有别的必填属性”“输出里有没有某个字段”时，本页即终点，不需要再在线抓取该资源页、查 API 元数据或全库检索。审阅流程与生效条件不属于已核实字段，见“生效判定”；其他部署模式若出现条件必选项，仍按官方资源定义核对：

- `Name`：必填 `String`，含义为签名名称，不允许更新。最终名称必须在创建前确定；经参数传入时也不要提交占位值，创建后不能靠资源属性更新改名。
- `Description`：可选 `String`，含义为申请说明，同样不允许更新。虽然可选，但一旦提交注册就应在创建前写清业务理由；不要打算创建后再补写，省略后如何补充官方摘录未给出，保持未知。
- 两个属性均不允许更新，意味着“先建后改”路径不成立：占位名称不能后续原地改名，申请说明也不能后续补写。
- 创建后确实需要变更时，官方摘录未给出变更路径；不要推断原地修改、删除重建或两者结果等价，先核对官方资源定义与服务行为，并评估对既有签名 ID 与下游引用的影响。
- `Name` 是签名名称，不是签名 ID；下游需要标识时应读取 `Id` 输出，不要把资源逻辑 ID、资源名称或 `Name` 当作标识。

## 调用方输入绑定

- 调用方点名用某个参数交付 `Name` 时，`Properties.Name` 直接绑定该参数；不要改用 `Description`、`Id` 或其他资源的输入，也不要把资源逻辑 ID 当作参数名。
- 需要无默认值参数时，省略 `Default` 即表达创建时必须传入。`Required` 只在前端体现是否必填，不影响参数验证（[ROS 参数定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；调用方未明确要求时，不要为了表达必填额外添加。

## 输出边界

可通过 `Fn::GetAtt` 读取的输出为 `CreatedTime`、`Description`、`Id`、`Name`、`Reason`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)）：

- `CreatedTime`：创建时间，官方标注 UTC+8。
- `Description`：申请说明，可作为创建输入，也可作为输出回读。
- `Id`：签名 ID，是下游引用签名实体的输出标识。
- `Name`：签名名称，可用于展示或核对注册结果。
- `Reason`：审阅建议，只出现在返回值中，不是可填输入；不要把 `Reason` 写入 `Properties`，也不要把人工填写的说明误放到该字段。

需要签名标识时按已核实的 `Fn::GetAtt` 读取 `Id`；官方摘录未说明 `Ref` 该资源返回什么，不要假设其等同于 `Id`。除上述输出外不推断其他返回属性；完整定义与可运行示例直接查官方资源页，不要按其他 PAI 资源的输出集合补齐。

## 生效判定

官方摘录未提供审核状态、生效状态或可用性字段，本页不推断签名何时生效：

- 资源栈创建成功只说明注册请求对应的资源操作完成，不能证明签名已通过审阅或已生效。
- 不要把 `CreatedTime` 存在、`Reason` 为空或有内容、`Id` 已返回或栈状态当作生效依据；这些输出分别回答创建时间、审阅建议和标识，不是状态字段。
- 签名何时生效、审阅流程如何推进、被拒绝后如何处理均保持未知；需要确认时查[PAI 官方文档](https://help.aliyun.com/zh/pai/)与[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)，不要用创建成功替代核实。

## 依赖与配置边界

- 已核实的输入只有 `Name` 与 `Description`。官方资源定义未要求先创建 PAI 工作空间或 DSW 实例；不要为了注册签名而追加 `ALIYUN::PAI::Workspace`、`ALIYUN::PaiDswApi::Instance` 或其他 PAIPlugin 资源。
- 若后续业务确需与其他资源组合，先核对对应资源官方定义与调用方点名要求，再建立引用或依赖。
- 签名注册是否影响业务可用性取决于签名生效后的业务链路；本页证据只覆盖 ROS 注册资源，不覆盖审阅流程、权限、配额或下游服务行为。

## 容易踩的坑

- 用占位名称先创建、打算后续改名：`Name` 不允许更新，路径不成立。
- 创建后再补写申请说明：`Description` 可选但不允许更新，须创建前定稿。
- 把 `Reason` 当作输入或申请说明：申请说明是 `Description`，`Reason` 是返回的审阅建议。
- 把创建成功当作已生效：摘录无审核或生效状态字段，保持未知并查官方资料。
- 用 `Name` 或资源逻辑 ID 冒充签名 ID：下游标识应读 `Id` 输出。
- 为签名注册补建工作空间或 DSW 实例：已核实输入不包含这些依赖，追加会引入未要求的生命周期。

字段、更新标注与输出集合依据：[ALIYUN::PAIPlugin::Signature](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)。审阅流程与生效条件入口见[PAI 官方文档](https://help.aliyun.com/zh/pai/)。
