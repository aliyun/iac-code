# 核验模板字段与引用

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

本页适用于生成或修改包含 `ALIYUN::ApiGateway::Instance`、`ALIYUN::ApiGateway::LogConfig`、`ALIYUN::ApiGateway::Signature`、`ALIYUN::ApiGateway::TrafficControlBinding`、`DATASOURCE::ApiGateway::Instance` 的 ROS 原生 JSON 模板时的字段核验、工具失败处置与交付前离线校验。目标是避免把未核实字段、错误资源类型的输出属性、超出请求的参数字段或环境网络问题误判为产品约束；本页只覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。常规场景按对应专题末尾的核对清单完成校验即可交付；本页用于开放交付的完整核验、未覆盖或被截断字段的核对与工具失败处置，不必在每次常规改写时通读。

## 五步操作

1. **读取知识页**：用 `read_file` 按完整 `knowledge://` 绝对路径读取。先读[产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)确定资源选型，再只读取模板实际用到的资源类型对应专题：[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)、[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)、[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)、[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)或[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)；仅含数据源的模板无需读新建专题，仅含日志配置、流控绑定或签名创建的模板无需读实例专题；调用方给出逻辑 ID、参数命名或引用写法约束时，下文「调用方绑定与命名逐项核对」规则必读。
2. **核对字段顺序**：本地入口与专题摘要 → 官方资源文档 → ROS `GetResourceType`。本地已覆盖当前模板所需字段、枚举和输出时，不为复核调用后两级：创建约束见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)，刷新语义与输出归属见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)，日志配置必填与输出边界见[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)，流控绑定必填、枚举与无返回值边界见[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)，签名必填、更新与输出边界见[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。只有仍未覆盖、被截断或版本冲突的约束才查官方文档或 `GetResourceType`，不得凭记忆补值；仍无法确认时在交付说明中明确指出，不得臆造取值。
3. **处理 `GetResourceType` 临时失败**：提示 `temporarily unavailable` 时，仅当调用用于缺失、被截断或冲突事实才等待后重试一次；本地已覆盖目标事实则不重试，直接继续。仍失败且本地无依据时报临时失败，不得判定 API 不受支持或猜测。
4. **处理文档查询失败**：DNS/网络错误（如 `Temporary failure in name resolution`）属环境网络限制而非关键词错误：不要循环换关键词重试，改用本地知识页与离线官方资料继续，并标注未核实字段。API 文档工具提示产品没有可用 API 版本（如 `No valid Alibaba Cloud API version is available for ApiGateway`）时，同样属工具元数据限制，不代表 ROS 类型或字段不存在：不要凭记忆猜测版本号或反复换参数重试，直接改用本地知识页与官方 ROS 文档链接，未核实字段照实标注。
5. **解析并复核模板**：写入后先用 Python `json` 模块（`json.load` / `json.loads`）确认 JSON 可解析（`ROSTemplateFormatVersion` 应为 `2015-09-01`），再按业务专题核对产品字段、枚举、条件必填、输出归属与参数字段最小化。JSON 语法通过只证明结构可解析，不证明库存、权限或产品语义。

## 产品离线校验清单

- 产品字段只按模板用到类型的对应专题逐项核对，未用到的类型不必读取其专题：[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)覆盖四项必填、枚举、`PrePaid` 条件必填 `PricingCycle`、`Duration` 周期分支、命名与 `Tags` 约束；[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)覆盖数据源必填 `InstanceId`、`RefreshOptions` 取舍与输出归属；[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)覆盖日志配置必填 `SlsProject`、`SlsLogStore` 与仅返回这两项的输出边界；[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)覆盖三项必填、命名约束、更新边界与仅返回 `SignatureId`；[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)覆盖四项必填、`ApiIds` 数量与 `StageName` 枚举、无 `Fn::GetAtt` 返回值和输入绑定排查。枚举取值必须在专题列出的官方枚举或 schema `AllowedValues` 内。
- 每个 `Ref` 目标是已声明资源、已声明参数或支持的 ROS 伪参数；每个 `Fn::GetAtt` 的第一元素是已声明资源逻辑 ID，第二元素属于该资源类型的合法输出属性。
- **调用方绑定与命名逐项核对（结构自洽≠符合约束）**：调用方以「`<A>` 对应 `<产品>` 的 `<T>`」这类句式指定目标资源时，**「对应」之前的 `<A>` 才是资源逻辑 ID，「产品的」之后的 `<T>` 只是 ROS 类型名段**；`<T>`（`Instance`、`LogConfig` 等）与属性名（`InstanceId`、`SlsProject` 等）都不是逻辑 ID 或参数名。不要因调用方未使用「逻辑 ID」字样就判定未指定，也不要把句尾类型名段当逻辑 ID——那会把类型名写进 `Resources` 键、参数名前缀与 `Ref`/`Fn::GetAtt` 第一元素，模板仍可解析且引用互相自洽，离线结构校验查不出；写入前先在调用方原文中分别圈出 `<A>` 与 `<T>`。调用方规定「未单独命名的参数按逻辑 ID 拼接属性原名命名」时，参数名 = `<A>` + 属性原名相连（如 `<A>SlsProject`、`<A>SignatureKey`、`<A>HttpsPolicy`），不是裸属性名，也不换成 `<T>` 前缀，且该约定适用于每一个外部输入参数；入参 `Type` 遵循资源属性定义：字符串用 `String`、整数用 `Number`、对象与列表用 `Json`（参数类型定义见[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。输出名、`Ref` 目标与 `Fn::GetAtt` 第一元素沿用调用方给定的输出名与 `<A>`；改掉逻辑 ID 后 JSON 仍可解析、引用仍自洽，却同时破坏参数命名约定、`Ref` 绑定与下游引用，须回读调用方文字逐项核对逻辑 ID、每个参数名与输出表达式。数据源侧 `InstanceId` 与逻辑 ID 的混淆见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)，日志配置侧的应用见[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)，签名侧业务输入误绑开关参数的应用见[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)，流控绑定侧列表属性不得误绑开关参数的应用见[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)。
- **调用方指定的引用写法原样保留**：调用方明确指定 `Ref`、`Fn::GetAtt` 或条件函数中的引用写法与操作数顺序时，逐项按指定写法输出；不要替换成另一种看似等价的写法——替换后 JSON 仍可解析、离线校验查不出，却偏离了调用方指定的表达式形态（`Fn::Equals` 等条件函数的操作数同样适用）。知识页示例写法只在调用方未指定时参考。
- 仅写入模板明确需要、必填或条件必填的属性，不主动补齐可选默认值；也不因本产品约束删除模板中其他非目标资源。
- **输出字段同样最小化**：调用方要求保留其余字段或限定输出内容时，`Outputs` 各项只保留调用方写出的字段（如 `Value`、`Condition`），不自行添加 `Label`、`Description`。官方输出语法中 `Value` 必填，`Description`、`Condition`、`Label` 等为可选（[输出（Outputs）](https://help.aliyun.com/zh/ros/user-guide/outputs)）；调用方限定输出内容时只保留其明确要求的字段，开放交付确需控制台别名或说明时再按官方语法添加，与调用方最小字段约束冲突时以调用方要求为准。
- **参数字段同样最小化**：调用方明确限定字段集合或要求不添加额外元数据时，参数定义只保留 `Type` 与调用方明确写出的字段（如 `Default`、`AllowedValues`、`NoEcho`、`Label`、`AssociationProperty`），未要求的 `Description` 等说明类字段不要自行添加。[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)说明 `Label`、`AssociationProperty`、`Description`、`Required` 等参数字段的作用，适用于开放交付的完整模板；与显式最小字段约束冲突时以调用方要求为准；调用方已给出命名与字段约束时直接按其执行，仅开放交付或约束未覆盖时参考，本页不重复其通用规则。
- **`AllowedValues` 不来自产品枚举**：资源定义中的属性枚举（如 `HttpsPolicy` 的三个取值）是属性取值合法性约束，用于核对调用方传入的实际取值是否合法，不构成给参数添加 `AllowedValues` 的依据。调用方以条件式措辞要求「对指定的取值限制使用 AllowedValues」时，仅当请求中确实对某个参数列出具体取值限制才触发；资源定义或知识页列有枚举不算「调用方已指定限制」，不要据「任务可能期望枚举约束」的猜测添加该字段。请求未列出具体限制时，该参数只保留 `Type` 与其他被明确要求的字段；调用方明确给出取值限制时，按请求写出的字段和值填写，不据产品枚举扩大或缩小取值集合。
- **`Required` 只是前端显示字段**：官方参数语法说明 `Required` 「仅在前端体现效果，并不影响参数的验证」，只在控制台标记参数是否必填；未设置 `Default` 的参数在创建资源栈未传值时 ROS 直接报错，即「无默认值的必填参数」由省略 `Default` 表达，不靠写 `Required: true` 实现（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方限定最小字段集合时，`Required` 属未要求的显示类元数据，与 `Label`、`Description` 一样不自行添加。
- 以上只覆盖模板结构与字段合法性，不宣称库存、权限、部署或运行时健康已验证。

## 官方资源定义

- `ALIYUN::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991
- `ALIYUN::ApiGateway::LogConfig`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-logconfig#concept-1949548
- `ALIYUN::ApiGateway::Signature`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature
- `ALIYUN::ApiGateway::TrafficControlBinding`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding
- `DATASOURCE::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance

模板整体结构、条件函数、输出语法与参数元数据分别见[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[输出（Outputs）](https://help.aliyun.com/zh/ros/user-guide/outputs)与[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
