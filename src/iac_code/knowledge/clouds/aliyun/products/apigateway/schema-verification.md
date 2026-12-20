# 核验模板字段与引用

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

本页适用于生成或修改包含 `ALIYUN::ApiGateway::Instance`、`ALIYUN::ApiGateway::LogConfig`、`ALIYUN::ApiGateway::Signature`、`ALIYUN::ApiGateway::SignatureBinding`、`ALIYUN::ApiGateway::TrafficControlBinding`、`ALIYUN::ApiGateway::PluginAttachment`、`ALIYUN::ApiGateway::VpcAccessConfig`、`DATASOURCE::ApiGateway::Instance` 的 ROS 原生 JSON 模板时的字段核验、工具失败处置与交付前离线校验。目标是避免把未核实字段、错误资源类型的输出属性、超出请求的参数字段或环境网络问题误判为产品约束；本页只覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。常规场景按对应专题末尾核对清单交付；本页用于开放交付完整核验、未覆盖或被截断字段核对与工具失败处置，不必每次常规改写通读。

## 五步操作

1. **读取知识页**：用 `read_file` 按完整 `knowledge://` 绝对路径读取。先读[产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)确定资源选型，再只读取模板实际用到的资源类型对应专题：[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)、[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)、[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)、[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)、[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)、[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)、[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)或[配置 VPC 授权让专有网络 API 对外服务](knowledge://clouds/aliyun/products/apigateway/create-vpc-access.md)；仅含数据源的模板无需读新建专题，仅含日志配置、流控绑定、插件绑定、签名创建、签名绑定或 VPC 授权的模板无需读实例专题；调用方给出逻辑 ID、参数命名或引用写法约束时，下文「调用方绑定与命名逐项核对」与「属性集合以目标资源定义为准」必读。
2. **核对字段顺序**：本地入口与专题摘要 → 官方资源文档 → ROS `GetResourceType`。第 1 步专题已覆盖当前模板所需字段、枚举和输出时，不为复核调用后两级；只有仍未覆盖、被截断或版本冲突的约束才查官方文档或 `GetResourceType`，不得凭记忆补值；仍无法确认时在交付说明中明确指出，不得臆造取值。
3. **处理 `GetResourceType` 临时失败**：提示 `temporarily unavailable` 时，仅当调用用于缺失、被截断或冲突事实才等待后重试一次；本地已覆盖目标事实则不重试，直接继续。仍失败且本地无依据时报临时失败，不得判定 API 不受支持或猜测。
4. **处理文档查询失败**：DNS/网络错误（如 `Temporary failure in name resolution`）与「No valid Alibaba Cloud API version is available for ApiGateway」都属环境或工具元数据限制，不代表 ROS 类型、字段或关键词不存在。ROS 资源字段按第 2 步查本地/官方 ROS 资源文档；调用 `aliyun_api_doc` 前先确认目标是已核实的 OpenAPI 动作，不要把 ROS 类型末段拼成 `CreateXxx` 动作或凭记忆猜版本/关键词。仍失败时改用本地知识页与离线官方资料继续，并照实标注未核实字段。
5. **解析并复核模板**：写入后先用 Python `json` 模块（`json.load` / `json.loads`）确认 JSON 可解析（`ROSTemplateFormatVersion` 应为 `2015-09-01`），再按业务专题核对产品字段、枚举、条件必填、输出归属与参数字段最小化。JSON 语法通过只证明结构可解析，不证明库存、权限或产品语义。

## 产品离线校验清单

- 产品字段只按模板用到类型的对应专题（路径见第 1 步）逐项核对，未用到的类型不必读取其专题：新建实例覆盖四项必填、枚举、`PrePaid` 条件必填 `PricingCycle`、`Duration` 周期分支、命名与 `Tags` 约束；只读查询覆盖数据源必填 `InstanceId`、`RefreshOptions` 取舍与输出归属；日志配置覆盖必填 `SlsProject`、`SlsLogStore` 与仅返回这两项的输出边界；后端签名覆盖三项必填、命名约束、更新边界与仅返回 `SignatureId`；签名绑定覆盖四项必填、`ApiIds` 列表与 100 上限、`StageName` 枚举、允许更新、无 `Fn::GetAtt` 返回值与复用保护；流控绑定覆盖四项必填、`ApiIds` 数量与 `StageName` 枚举、无 `Fn::GetAtt` 返回值和输入绑定排查；插件绑定覆盖 `ApiId`、`PluginId`、`StageName` 三项必填且均不允许更新、`StageName` 枚举、绑定或解绑前 API 须处于发布状态、仅返回 `ApiId` 与 `PluginId`；VPC 授权覆盖 `InstanceId`、`Name`、`Port`、`VpcId` 四项必填、后端归属、名称唯一、端口对应与无 `Fn::GetAtt` 返回值。枚举取值必须在专题列出的官方枚举或 schema `AllowedValues` 内。
- 每个 `Ref` 目标是已声明资源、已声明参数或支持的 ROS 伪参数；每个 `Fn::GetAtt` 的第一元素是已声明资源逻辑 ID，第二元素属于该资源类型的合法输出属性。创建资源与只读查询的合法输出集不同，出现类型或输出错误时分别核对，不跨类型代取。
- **调用方绑定与命名逐项核对（结构自洽≠符合约束）**：调用方以「`<A>` 对应 `<产品>` 的 `<T>`」指定目标资源时，`<A>` 是资源逻辑 ID，`<T>`（如 `Instance`、`LogConfig`）只是类型名段，属性名也不是逻辑 ID 或参数名；未出现「逻辑 ID」字样也按此识别。把 `<T>` 当逻辑 ID 会生成可解析且引用自洽的键名、参数前缀与 `Ref`/`Fn::GetAtt` 第一元素，离线校验查不出；写入前先圈出 `<A>` 与 `<T>`。调用方规定「未单独命名的参数按逻辑 ID 拼接属性原名」时，每个外部输入参数名 = `<A>` + 属性原名（如 `<A>SlsProject`），不是裸属性名或 `<T>` 前缀；入参 `Type` 按调用方声明与官方示例核对：字符串常用 `String`、整数 `Number`，JSON 对象/列表可用 `Json`，不因 List 擅自改型（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。输出名、`Ref` 目标与 `Fn::GetAtt` 第一元素沿用调用方给定值。资源侧按第 1 步专题核对：数据源 `InstanceId`、日志两项、签名三项、签名绑定四项与 `ApiIds` 列表、流控列表、插件三项、VPC 四项及输出。
- **属性集合以目标资源定义为准**：按「根据资源定义补齐全部必填属性」生成模板时，先逐项列出目标类型的全部必填，再定输入来源；输出只取部分属性、调用方要求最小字段或「不添加额外字段」，都不能删必填。不要按名称相近的其他资源补字段或补参数：`ALIYUN::ApiGateway::VpcAccessConfig` 官方正文只列 `InstanceId`、`Name`、`Port`、`VpcId` 四项，写入 `VswitchId` 等其他资源输入会同时引入不存在的属性与多余参数；`ALIYUN::ApiGateway::PluginAttachment` 只列 `ApiId`、`PluginId`、`StageName` 三项必填且均不允许更新，漏写 `StageName` 仍缺必填；换成流控绑定的 `ApiIds`、`GroupId`、`TrafficControlId` 会引入不存在的属性，两类绑定的属性集与输出集不能互换。出现输入参数问题时，逐个资源核对调用方的明确绑定、其余参数的命名规则和下游引用，检查是否误用另一资源的输入；字段边界与误配排查见[配置 VPC 授权让专有网络 API 对外服务](knowledge://clouds/aliyun/products/apigateway/create-vpc-access.md)与[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)。
- **调用方指定的引用写法原样保留**：调用方明确指定 `Ref`、`Fn::GetAtt` 或条件函数中的引用写法与操作数顺序时，逐项按指定写法输出；不要替换成另一种看似等价的写法——替换后 JSON 仍可解析、离线校验查不出，却偏离了调用方指定的表达式形态（`Fn::Equals` 等条件函数的操作数同样适用）。知识页示例写法只在调用方未指定时参考。
- 仅写入模板明确需要、必填或条件必填的属性，不主动补齐可选默认值；也不因本产品约束删除模板中其他非目标资源。
- **输出字段同样最小化**：调用方限定输出内容时，`Outputs` 各项只保留其写出的字段（如 `Value`、`Condition`），不自行添加 `Label`、`Description`；官方输出语法中 `Value` 必填，其余可选（[输出（Outputs）](https://help.aliyun.com/zh/ros/user-guide/outputs)）。开放交付确需控制台别名或说明时再按官方语法添加，与调用方最小字段约束冲突时以调用方要求为准。
- **参数字段同样最小化**：调用方限定字段集合或不加额外元数据时，参数定义只保留 `Type` 与其明确写出的字段（如 `Default`、`AllowedValues`、`NoEcho`、`Label`、`AssociationProperty`），未要求的 `Description` 等不自行添加。[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)说明各参数字段作用，适用于开放交付；与显式最小字段约束冲突时以调用方要求为准。
- **`AllowedValues` 不来自产品枚举**：资源属性枚举（如 `HttpsPolicy` 的三个取值、`SignatureBinding`/`TrafficControlBinding`/`PluginAttachment` 的 `StageName` 环境枚举）用于核对传入取值是否合法，不是给参数添加 `AllowedValues` 的依据。调用方要求「对指定的取值限制使用 AllowedValues」时，仅当请求确实对某参数列出具体取值限制才触发；知识页或 schema 列有枚举不算已指定，不要据猜测添加，也不据产品枚举扩大或缩小调用方给出的取值集合。
- **`Required` 只是前端显示字段**：官方参数语法说明 `Required` 仅在前端体现效果、不影响参数验证；未设置 `Default` 的参数在创建栈未传值时 ROS 直接报错，即「无默认值的必填参数」由省略 `Default` 表达。调用方限定最小字段集合时，`Required` 与 `Label`、`Description` 一样不自行添加（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 以上只覆盖模板结构与字段合法性，不宣称库存、权限、部署或运行时健康已验证。

## 官方资源定义

- `ALIYUN::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991
- `ALIYUN::ApiGateway::LogConfig`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-logconfig#concept-1949548
- `ALIYUN::ApiGateway::Signature`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature
- `ALIYUN::ApiGateway::SignatureBinding`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signaturebinding#concept-61483-zh
- `ALIYUN::ApiGateway::TrafficControlBinding`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding
- `ALIYUN::ApiGateway::PluginAttachment`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment
- `DATASOURCE::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance
- `ALIYUN::ApiGateway::VpcAccessConfig`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig

模板整体结构、条件函数、输出语法与参数元数据分别见[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[输出（Outputs）](https://help.aliyun.com/zh/ros/user-guide/outputs)与[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
