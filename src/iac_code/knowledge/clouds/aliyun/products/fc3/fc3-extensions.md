# 域名、版本发布与部署期调用（FC3）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

函数本体与触发器之外，FC3 还提供域名、版本、部署期调用与 VPC 绑定等独立资源，均围绕函数级对象组织，不使用 Service 层级。函数已存在时函数名由参数 `Ref` 传入；同栈新建时用 `Fn::GetAtt` 取 `ALIYUN::FC3::Function` 的 `FunctionName`。

## ALIYUN::FC3::CustomDomain（自定义域名）

以自有域名对外提供函数服务时声明，含路由、证书与鉴权配置（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain)）。必填：`DomainName`（String，须填写已在阿里云备案或接入备案的域名）、`Protocol`（String，取值 HTTP、HTTPS 或 HTTP,HTTPS）、`AuthConfig`（Map，鉴权配置）。可选：`CertConfig`（HTTPS 证书信息）、`RouteConfig`（访问 PATH 到函数的路由映射）、`TlsConfig`、`WafConfig`（Web 应用防火墙），子字段结构见官方类型页。

更新行为：`DomainName` 不允许更新；`Protocol`、`AuthConfig` 及上述可选属性均允许更新。`Fn::GetAtt`：`DomainName`。启用 HTTPS 需要证书；路由指向的函数须存在；域名解析与备案状态在目标账号核实。HTTP 触发器自带的公网/内网地址与自定义域名是不同入口，见[配置事件触发器](knowledge://clouds/aliyun/products/fc3/trigger.md)。

不要与旧版 `ALIYUN::FC::CustomDomain` 混用：后者属 FC 2.0 服务层级，路由必填 `ServiceName`，协议、证书单行转义与不可更新字段的排查见[旧版自定义域名配置排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-customdomain.md)。

## ALIYUN::FC3::FunctionVersion（发布函数版本）

把函数当前配置发布为版本，供后续按版本引用或让触发器 `Qualifier` 绑定固定版本（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functionversion)）。必填 `FunctionName`（String），可选 `Description`（String），两者均标注不允许更新；目标函数须已存在或同栈声明。`Fn::GetAtt`：`FunctionName`、`Description`、`CreateTime`、`LastModifiedTime`——没有 `VersionId`，不要套用旧版服务级 `ALIYUN::FC::Version` 的返回值（`ServiceName`、`VersionId`，见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)）；两者是函数级与服务级两套版本类型，字段不可混用、不要互相替代。

## ALIYUN::FC3::FunctionInvoker（部署期主动执行函数）

在栈创建/更新时主动调用函数（如初始化数据），见[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functioninvoker)。它不是事件触发器，长期事件入口用 `ALIYUN::FC3::Trigger`（见[配置事件触发器](knowledge://clouds/aliyun/products/fc3/trigger.md)）。必填 `FunctionName`（String，允许更新）；是否真正触发调用由 `ExecuteVersion`（Integer）控制：创建时不指定则不触发调用，更新时该值发生变化且变化后为整数才触发。可选：`Async`（Boolean，是否异步调用）、`Event`（String，自定义函数入参，执行时按 UTF-8 字符串传递，二进制内容先 Base64 编码再传入）、`CheckError`（是否检查调用结果）、`CheckAsyncInvocation`（Map，异步调用检查设置）、`Qualifier`（指定调用的版本）、`ServiceRegionId`（函数所属地域，不允许更新）。

`Fn::GetAtt`：`ResultType`（`Async` 为 true 且 NoResult 表示无调用结果；同步调用 Success/Failure 表示执行成功/失败）、`Result`（NoResult 时为空；成功时为函数返回的 UTF-8 字符串，返回二进制需先 Base64 编码，否则 ROS 视为执行失败；失败时为报错信息）、`Events`（异步调用事件）、`TaskId`（异步任务 ID）。调用结果依赖函数代码、权限与网络，执行成功与否属运行时事实，离线校验不能证明。

## ALIYUN::FC3::VpcBinding（函数级 VPC 绑定）

为 FC3 函数创建 VPC 绑定（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-vpcbinding)）。`FunctionName`（String）必填，`VpcId`（String）可选，两者均标注不允许更新；`Fn::GetAtt` 返回 `VpcId`。绑定的访问控制语义与数量限制以官方类型页和产品文档为准。

注意区分三个概念：`Function.VpcConfig` 是函数访问 VPC 内资源的网络配置（见[创建与配置函数](knowledge://clouds/aliyun/products/fc3/function.md)）；旧版 `ALIYUN::FC::Service` 的 `VpcBindings` 列表限定函数仅能通过指定 VPC 调用（见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)）；本类型是 FC3 的独立绑定资源，不要套用旧版 `VpcBindings` 列表或 `VpcConfig` 的写法。函数自身的网络出站与访问入口/调用来源是两个方向：自定义域名、VPC 绑定管入口与来源，`VpcConfig` 与顶层 `InternetAccess` 管函数自身访问，不能互相替代。
