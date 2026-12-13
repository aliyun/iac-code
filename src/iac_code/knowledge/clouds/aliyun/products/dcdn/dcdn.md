# 全站加速 DCDN

全站加速 DCDN 为接入域名同时加速动态与静态内容：静态请求优先由边缘节点缓存响应，动态请求通过智能选路回源，适合动静混合的站点、接口与在线业务（[产品简介](https://help.aliyun.com/zh/dcdn/product-overview/what-is-dcdn)）。在 ROS 原生模板中用 `ALIYUN::DCDN::Domain` 添加一个加速域名并绑定回源地址；创建后从输出属性 `Cname` 取得 DCDN 分配的 CNAME，把业务域名解析到该地址完成接入。资源定义与属性约束见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)。

## 核心选型

- 何时声明：需要把加速域名的创建纳入资源栈编排时声明本资源。一个资源只添加一个加速域名，必填输入仅 `DomainName`（加速域名）与 `Sources`（回源地址列表，最多 20 项）。源站可以是已有服务，官方资源定义不强制同栈声明其他资源。接入前提、域名格式、源站类型与主备回源见[域名接入与回源配置](knowledge://clouds/aliyun/products/dcdn/domain-onboarding.md)。
- 加速区域：`Scope` 默认 `domestic`（中国内地），另有 `overseas`、`global`；非默认区域与 `TopLevelDomain` 存在账号适用条件，启用前先确认资格。区域含义与资源组、标签等可选能力见[加速区域与可选能力](knowledge://clouds/aliyun/products/dcdn/acceleration-scope.md)。
- 复用与环境切换：域名已在别处接入时不要重复声明；按环境条件启停创建，并让引用其属性的输出带相同条件，见[环境切换与输出引用](knowledge://clouds/aliyun/products/dcdn/conditional-deployment.md)。
- 配置迁移与更新：把控制台或旧栈管理的域名配置纳入资源栈，或入栈后调整回源地址、加速区域等字段时，先按[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dcdn/config-migration.md)区分可栈内更新项与不可更新项，核对线上现状并核实替换风险后再变更。

## 关键约束

- 属性层级、列表项嵌套结构与输出以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)或 ROS `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）为准；不要凭字段名或 DCDN OpenAPI/SDK 参数推断 ROS 层级，无法确认时如实标注，不虚构取值。
- 字段核对顺序（知识库 → 调用方约束与官方摘录 → `GetResourceType` → 文档直链）、离线与在线校验分工，以及联网临时失败的重试与回退，见[配置核对与故障回退](knowledge://clouds/aliyun/products/dcdn/verification-and-fallback.md)。

## 通用 ROS 参考

- 模板结构、资源引用、条件部署与内建函数：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数规范（AssociationProperty、Label、NoEcho 等）：[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
