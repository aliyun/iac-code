# 挂载服务资源

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

`ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 用于服务提供方把一个已有后端资源挂载到已创建的终端节点服务。它只维护“服务 ↔ 后端”关系，不创建负载均衡实例，也不替代后端服务器配置。完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment) 为准。

## 何时采用

- 终端节点服务已存在，需要增量添加一个后端资源。
- 后端在服务创建后才确定，或与终端节点服务分属不同生命周期。
- 单个挂载关系需要独立管理，而不是写在 `VpcEndpointService.Resource` 列表内。
- 当前 schema 明确通过 Attachment 挂载 `slb`/`alb`/`nlb`；服务侧内联 `Resource` 与服务级 `ServiceResourceType` 的可用取值未在摘录中完整列出，挂载 CLB 之外类型前先核对对应 schema。

建服务时后端已确定且无需分开管理时，直接用内联 `Resource`，见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。同一后端资源只在一种挂载方式中出现；重复声明会造成重复挂载与配置漂移。

## 依赖与引用

依赖顺序是“终端节点服务 → 服务资源挂载 → 终端节点”。同栈挂载时，`ServiceId` 用 `Fn::GetAtt` 取已声明服务的 `ServiceId`；跨栈或已有服务用参数传入。后端实例是已有资源，`ResourceId` 引用对应参数。最短局部结构：

```json
{"ServiceId":{"Fn::GetAtt":["<终端节点服务逻辑ID>","ServiceId"]},"ResourceId":{"Ref":"<服务资源参数>"},"ResourceType":"slb"}
```

终端节点与 Attachment 各自引用同一个服务时，二者之间没有隐式先后；要求“先挂载后端、再建立连接”时，由终端节点资源在资源级别显式 `DependsOn` 挂载资源：

```json
{"DependsOn":"<服务资源挂载逻辑ID>"}
```

`DependsOn` 与 `Type`、`Properties` 平级。使用方接入细节见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)。

## 配置决策

- `ServiceId`、`ResourceId`、`ResourceType` 三个属性全部必填，且创建后均不可更新；变更任一取值需替换挂载资源。
- `ResourceType` 取 `slb`（CLB）、`alb`（ALB）、`nlb`（NLB），必须与后端实例实际类型一致；完整取值以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment) 为准。不得把本资源枚举直接回填到 `VpcEndpointService` 的内联列表或服务级属性，两处取值按各自 schema 核对。
- `Fn::GetAtt` 可取 `ResourceId`、`ServiceId`、`ResourceType`，适合同栈输出挂载关系或后续核对。
- 挂载完成只说明后端已关联服务；跨账号仍需白名单和审批，实际流量还受后端服务、使用方安全组和网络状态影响。

## 容易踩的坑

- 本资源没有 `ZoneId` 属性。CLB 的可用区在 `VpcEndpointService.Resource[].ZoneId` 中表达；ALB/NLB 的可用区由负载均衡自身配置决定。不要按 API/SDK 参数或内联列表向 Attachment 添加额外字段。
- 不要用本资源创建后端实例，也不要把后端服务器、监听器等配置写成挂载属性。
- 跨栈或跨账号时不要凭示例名称推断服务 ID；使用已声明参数或提供方输出。
- 挂载关系与内联 `Resource` 二选一，不要重复管理同一后端。
