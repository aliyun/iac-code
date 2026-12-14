# 管理 FC3 自定义域名 Web 入口

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

需要用已备案的自有域名访问 FC 3.0 函数，并把域名、HTTPS 证书与“路径到函数/版本/别名”的路由交给 ROS 管理时，使用 `ALIYUN::FC3::CustomDomain`（[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain)）。它是创建或配置自定义域名的管理资源，不是只读数据源，也不创建函数、触发器、证书材料或 WAF 资源本体。持续事件入口用 [FC3 Trigger](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)，部署期执行函数用 [FunctionInvoker](knowledge://clouds/aliyun/products/fc3/deploy-time-invoke-fc3-function.md)，三者用途不同、可并存、不可互替。

## 依赖与创建前条件

- `DomainName` 必填，填写已在阿里云备案或接入备案的自定义域名；备案状态、DNS 解析、证书材料与 WAF 生效条件由部署方在目标账号确认，模板校验不能证明这些外部条件成立。
- `Protocol` 必填，取值为 `HTTP`、`HTTPS`、`HTTP,HTTPS`；协议须与证书、TLS 与客户端访问方式匹配。
- `AuthConfig` 必填；`CertConfig`、`RouteConfig`、`TlsConfig`、`WafConfig` 可选、按场景启用。`AuthConfig` 常见示例是用 `AuthType` 指定 `function` 认证，完整内部结构以官方 Schema 为准，不把示例当校验白名单；认证、WAF 与重写规则不凭 FC 2.0、触发器或 API/SDK 字段推断。
- 启用 HTTPS 证书时，`CertConfig` 的 `CertName`、PEM 格式 `Certificate` 与 `PrivateKey` 均必填。提交 `TlsConfig` 时，`CipherSuites` 与 `MinVersion` 必填，加密套件最多 100 个，`MaxVersion` 可选（`MinVersion` 常见枚举为 `TLSv1.2`、`TLSv1.3`）；完整约束以官方 Schema 为准。
- 路由目标函数必须已存在：复用既有函数时函数名由输入参数传入；同栈新建函数时用 `Fn::GetAtt` 读取 [FC3 Function](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md) 的 `FunctionName`，让域名配置依赖函数先就绪。不要为配置域名而在栈内重建既有函数、触发器或 VPC 绑定。
- `RouteConfig.Routes` 最多 100 条；每条路由用必填的 `FunctionName`、`Path`、`Qualifier` 分别指向函数、路径匹配规则和版本或别名。`Methods` 与 `RewriteConfig` 为可选字段，官方 Schema 列出的常见方法包括 `HEAD`、`GET`、`POST`、`PUT`、`DELETE`、`PATCH`、`OPTIONS`，是否启用与重写结构按业务流量设计并核对官方定义。
- 只读查询既有域名信息时，先在 [FC3 资源目录](https://help.aliyun.com/zh/ros/fc3-resources)确认可用数据源类型；创建资源与只读数据源的返回属性分别核对，不互相替代。

## 可修改范围与替换规划

官方 Schema 把更新能力分为两类，变更前先判断请求落在哪一类：

- **允许更新**：`Protocol`、`AuthConfig`、`CertConfig`、`RouteConfig`、`TlsConfig`、`WafConfig`。更换证书、调整认证、修改 TLS 或 WAF、调整可更新路由字段，可以按更新请求处理。
- **路由内可更新**：`FunctionName`、`Path`、`Qualifier`。调整路由目标函数、路径或版本/别名会改变后续请求进入哪个函数版本，但不改变函数本体。
- **不允许更新**：`DomainName`，以及路由内 `Methods`、`RewriteConfig`。这些字段不能当作原地改值目标。
- 更换 `DomainName` 时按替换规划：先准备目标域名的备案、DNS 与证书条件，声明目标域名资源，迁移下游引用，再处置旧域名资源；不为换域名重建既有函数与触发器。
- 请求变更路由内 `Methods` 或 `RewriteConfig` 时，不能把它当作原路由条目上的可更新字段；先形成包含目标值的新路由配置，并同步核对受影响的输出与下游引用。官方 Schema 只给出“不允许更新”，未给出替换粒度与服务端变更时序；实际变更集按官方 Schema 和部署结果确认，本页不推断为仅替换单条路由。

常见请求可按下表选择处置路径；未列出的字段先回查官方 Schema，不把本表当作完整字段白名单：

| 变更请求 | 处置路径 | 必须保留 | 需要同步核对 |
|---|---|---|---|
| 只换 `CertConfig`、`AuthConfig`、`TlsConfig` 或 `WafConfig` | 顶层允许更新，按最小差异改该配置 | `DomainName`、`Protocol` 与未涉及的其余配置；既有参数、资源声明、`Conditions`、`Outputs` | 证书、认证、TLS、WAF 生效条件与客户端兼容性；`DomainName` 输出表达式不变 |
| 只改某条路由的 `FunctionName`、`Path`、`Qualifier` | 路由内允许更新，仅改该条目标值 | 其他路由条目及其中 `Methods`、`RewriteConfig`；路由外配置 | 受影响路径的转发目标；函数、触发器、VPC 绑定不随之重建 |
| 只改 `Protocol` | 顶层允许更新，同时满足证书/TLS 配套 | 域名与其余配置 | 客户端访问方式、证书与外部 DNS 条件 |
| 更换 `DomainName` | 不可原地改值，按替换规划声明目标域名资源 | 既有函数、触发器、VPC 绑定、参数与输出 | 旧域名资源的输出和下游引用改指新资源；备案、DNS、证书条件 |
| 修改路由内 `Methods` 或 `RewriteConfig` | 不可原地改值，按替换规划形成目标路由配置 | 未涉及的路由与路由外配置 | 受影响路由的方法或重写行为；输出与下游引用逐项回读 |

## 部分更新：只改被请求字段

用户已把既有 Web 入口纳入栈管理，之后只请求更换证书、调整认证或修改某条路由时，不要把这次请求当成整份域名配置重写：

1. 先读取原始模板或当前栈内声明，逐项识别被请求的属性与值；改写后按原始模板逐项比对差异，确认未请求的域名属性、其他路由条目、既有参数、既有资源声明、`Conditions` 与 `Outputs` 保持原样。不要用请求片段、示例值或默认值重建整份域名资源。可选字段一旦在既有声明中出现，更新模板继续显式携带原值；未出现的可选字段不自行补默认值。逐键回读序列化后的模板差异，确认新增、删除、修改只落在被请求字段。
2. 对可更新字段做最小差异：只请求换证书时，保留原协议、认证、路由、TLS 与 WAF，新 `CertConfig` 仍须完整提交必填的 `CertName`、`Certificate` 与 `PrivateKey`；只请求调整一条路由的函数名、路径或版本/别名时，该条目仍须带必填的 `FunctionName`、`Path`、`Qualifier`，其他路由条目按原值逐条保留，路由外配置不变。`RouteConfig.Routes` 按整份列表提交，未请求条目保持原顺序与原对象，不做规范化或重排。
3. 不要因部分更新而新增未请求的证书、TLS、WAF 或认证字段；不要删除仍被引用的既有参数。被替换下来的原参数若未明确要求删除，继续保留声明；参数名、字段值与下游引用不因新增或修改域名而改名。
4. 复用既有函数、触发器或 VPC 绑定时，只修改 CustomDomain 相关声明；该资源管理入口配置，不接管这些资源的生命周期。
5. 若请求触及 `DomainName`、`Methods` 或 `RewriteConfig`，转入替换规划，不要通过改写其他可更新字段来伪装不可更新字段的变更。

## 引用影响与回读

- 原地更新不改变资源逻辑 ID 或 `Fn::GetAtt` 目标；替换域名时才需要迁移逻辑 ID、输出与下游引用。
- 该资源可通过 `Fn::GetAtt` 输出 `DomainName`。域名资源被替换后，原先引用旧资源 `DomainName` 的输出或下游资源须同步指向新资源；引用目标不同代表不同入口。未替换域名时，既有输出表达式与输出值不应因无关配置更新而改变。
- 路由中的函数名、路径或版本/别名变化会改变实际转发目标；函数、触发器与 VPC 绑定本身不必随之重建，除非业务明确要求。协议、证书或 TLS 变化会影响客户端兼容性，变更前列出外部 DNS 记录、客户端与下游引用，只同步受影响项。
- 写完回读：逐个资源核对 `Resources` 键、`Properties` 中每个 `Ref` 指向的参数名、`Fn::GetAtt` 的资源与属性、路由中的函数名/版本或别名，确认没有把函数、触发器或认证输入误挂到域名资源上；未请求资源没有被新增、删除或改名。
- 输出只索取官方 Schema 列出的 `DomainName`；创建资源与只读数据源的返回属性各自独立，不能用函数、触发器或其他资源的输出替代，也不要凭 FC API 返回字段臆造 ROS 输出。
- 外部化资源属性为输入参数时，参数名按资源逻辑 ID 加属性原名；类型遵循 Schema，对象/列表用 `Json`，整数用 `Number`。资源必填与可更新性由 CustomDomain Schema 决定；参数层命名、默认值、说明性元数据（如 `Description`）、前端标记与输出绑定按调用方明确要求处理，未要求的不自行添加。仅指定取值限制时写 `AllowedValues`，仅对象/列表参数按要求启用 `NoEcho`（[ROS Parameters 参数定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 易错边界

- 把 `DomainName` 当作可原地更新；把 `Methods` 或 `RewriteConfig` 当作可原地修改。
- 部分更新时重写整份路由、证书、TLS 或 WAF 配置，或删除未请求的参数与输出。
- 为配置或更换域名而在栈内重建既有函数、触发器或 VPC 绑定。
- 把可选的 `RouteConfig` 当必填并漏写必填 `AuthConfig`；跨资源族套用 FC 2.0 服务层字段；在未核对 Schema 时推断认证、WAF、重写规则和输出属性。
- 为参数自行添加 `Description` 等说明性元数据，或把参数层字段当作资源必填属性。
- 忽略备案、DNS、证书有效性与 WAF 的账号级前置条件，把离线模板校验当成云端生效验证。
- 本页未覆盖的字段、完整枚举与嵌套结构以[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain) 与函数计算产品文档为准，确认后再写入模板。
