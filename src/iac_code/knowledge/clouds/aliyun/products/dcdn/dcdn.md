# 全站加速 DCDN

全站加速 DCDN 把业务域名接入阿里云加速网络，为动静态内容提供混合加速。在 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中，用 [`ALIYUN::DCDN::Domain`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain) 新建一个加速域名，把加速域名（`DomainName`）与源站列表（`Sources`）绑定，由栈管理其创建、更新与释放；域名与回源配置由调用方提供。

## 核心选型

- **新建接入还是复用已有域名**：需要域名接入与回源配置随本栈生命周期管理时，声明 `ALIYUN::DCDN::Domain`；域名已在栈外接入 DCDN 或由其他栈管理时，不要重复声明本资源，改为引用既有域名信息，避免同一域名被栈内栈外双重管理。接入情况以 DCDN 控制台或官方查询接口为准。
- **最小输入与源站依赖**：必填属性只有 `DomainName` 与 `Sources`；源站由 `Sources` 自身描述，官方资源定义未要求同栈创建其他配套资源。复用既有源站时把源站信息作为参数整体传入，源站也在本栈创建时通过引用建立依赖。域名与回源怎么填、敏感回源如何传参、接入后如何取输出，见[接入加速域名与配置回源](knowledge://clouds/aliyun/products/dcdn/add-accelerated-domain.md)。
- **加速区域与可选能力**：`Scope` 默认 `domestic`；非默认区域与 `TopLevelDomain` 存在账号/白名单适用限制，健康检查、标签、资源组各有启用条件，判断见[选择加速区域与可选能力](knowledge://clouds/aliyun/products/dcdn/choose-scope-and-options.md)。
- **是否按环境条件创建**：同一模板要在不同环境选择性接入域名时，用模式参数加条件同时控制资源与输出，组合方式见[按环境条件创建加速域名](knowledge://clouds/aliyun/products/dcdn/conditional-domain-by-environment.md)。
- **接入后的引用**：资源提供 `Arn`、`Cname`、`DomainName` 三个输出属性；DNS 指向从 `Cname` 输出取值，取值与引用方式见[接入加速域名与配置回源](knowledge://clouds/aliyun/products/dcdn/add-accelerated-domain.md)。

## 关键约束与查询入口

- 官方摘录未覆盖的细节（`Sources` 列表项嵌套结构、`Tags` 的 `Key`/`Value` 约束、`Scope` 账号适用条件全文）使用前必须查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)或 ROS `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`），不凭字段名或 DCDN OpenAPI/SDK 参数推断 ROS 层级；查不到的细节如实标注未确认，不虚构取值。
- 查询顺序：本页与专题 → 官方资源文档 / `GetResourceType` → 官方文档搜索补充。
- 模板校验通过只说明结构合法，不代表云端部署、库存、权限或运行时健康已验证。

## 通用 ROS 导航

- 模板结构、资源引用、条件部署与内建函数：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数规范（`AssociationProperty`、`Label`、`NoEcho` 等）：[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
