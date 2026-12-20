# 按接入对象判断是否发布终端节点服务

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

主入口已给出“谁发布、声明哪些资源”的选型结论，本页只补集成范围核对顺序、服务名称来源与访问控制归属，不重复分支结论。官方[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)按接入对象区分访问已集成私网连接的阿里云服务与共享用户自建服务两类场景。后端类型与地域限制见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，字段与返回见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。不要对任何私网访问都套用“发布终端节点服务＋创建终端节点”的同一套模板。

## 集成范围核对顺序

1. **核对集成范围**：目标是阿里云服务时，按官方[集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)清单核对该服务与目标地域是否已集成，以及是否处于公测、需要申请或授权。清单说明创建终端节点时若无法选择该服务，应联系服务提供方确认账号已加入该服务的白名单授权。清单之外或无法核实的服务，不得写成“已集成私网连接”。
2. **两条分支都不成立时**：目标阿里云服务不在集成清单内或集成状态无法核实时，不要改用自建发布分支凑套模板——该分支发布的是用户自己 VPC 内已存在、支持 PrivateLink 的后端负载均衡实例，不能把阿里云服务当作自建后端发布。此时回到该服务自身的接入文档确认私网访问方式，并把集成范围与连通性保留为未核实项。

## 访问已集成阿里云服务：名称来源与核对项

- **服务名称来源**：创建终端节点时用 `ServiceName` 指定阿里云服务名称，取值以清单中对应服务与地域的条目为准，不是自建服务名，也不能在创建前臆造固定值。清单中的名称前缀并不统一：既有 `com.aliyuncs.privatelink.<地域>.<服务>` 形式，也有 `com.aliyuncs.dashscope` 等其他前缀，个别服务按实例给出名称。这些只是常见示例，不能当成通用命名规则或校验白名单。
- **网络前置**：使用方 VPC、交换机、安全组就绪；本地数据中心客户端先经高速通道、VPN 网关或云企业网等组网产品与该 VPC 建立网络连接，再经 VPC 内的终端节点访问。未核实的集成范围或连通性不得写成已支持。
- **访问控制在使用方侧**：接口终端节点可选设置终端节点策略与安全组，控制哪些客户端资源能访问；反向终端节点用安全组控制阿里云服务可访问的客户端范围；网关型负载均衡终端节点 GWLBe 通过自定义 VPC 路由策略控制。这些是使用方侧配置，不同于自建服务提供方的账号白名单。终端节点结构与依赖见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 共享自建服务：责任与名称来源

- **责任划分**：提供方负责后端、白名单、审批、带宽与计费（分工见主入口选型表）；使用方负责终端节点所属 VPC、交换机、安全组与客户端访问域名，不承担发布责任。
- **服务名称来源**：自建服务名是服务创建后生成的 `ServiceName` 或 `ServiceId`，不是阿里云服务清单里的名称；引用与跨栈传递见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。终端节点侧 `ServiceId` 与 `ServiceName` 二选一，不同时填写。
- **后端与挂载**：后端类型、同地域与跨地域限制见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)；内联还是独立挂载按主入口的生命周期判断，字段与类型层级见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)和[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。

## 容易踩什么坑

- 访问阿里云服务却套用自建发布模板：多声明终端节点服务与挂载资源、虚构后端与白名单，把阿里云已完成的发布责任错放到用户侧。
- 共享自建服务却只创建终端节点：没有已发布的服务，使用方没有可关联的服务名称，接入不成立。
- 接入他方已发布的自建服务时套用提供方模板：消费侧只需终端节点与对端给出的服务标识，重复声明终端节点服务与挂载会多出无人接入的服务和后端挂载关系。
- 混用两类服务名称来源：阿里云服务名称出自官方清单，自建服务名称出自提供方服务输出，二者不可互换或臆造；也不要把清单中的某个名称示例当成所有服务与地域通用的格式。
- 把未核实的服务、地域或连通性写成已支持；把产品场景支持的 NLB/CLB/ALB 直接当作目标 schema 的完整枚举，或把服务级类型与列表项后端类型混用。
- 把网关终端节点与 PrivateLink 接口终端节点混为一谈：官方说明网关终端节点不依赖 PrivateLink，仅支持访问有限的阿里云服务。
- 把“仅消费外部服务时不声明服务”误推为消费场景不需要任何资源：使用方仍需创建 `ALIYUN::PrivateLink::VpcEndpoint`。

## 边界

官方正文另有“访问网络虚拟设备”场景（涉及网关型负载均衡），其发布判断不在本页两条分支内，本页不展开；提供方能否把 GWLB 作为独立挂载后端，先按[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)的后端类型准入核对，消费侧 GWLBe 或终端节点 `EndpointType` 不是挂载证据。反向终端节点与 GWLBe 的准入与可用条件以目标 schema 和官方文档为准，见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 来源

- [什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)：场景一（访问阿里云服务）与场景二（共享用户自建服务）的责任划分、服务名称指定方式、消费侧在自己 VPC 指定服务名称创建接口终端节点的做法，以及网关终端节点不依赖 PrivateLink 的说明。
- [集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)：已集成服务与地域、阿里云服务名称、公测与白名单授权要求的核对入口。
- [同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)：支持的服务资源类型与计费方式、跨地域共享的可用区数量要求。
- [ALIYUN::PrivateLink::VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[ALIYUN::PrivateLink::VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：目标 schema、属性约束与输出属性。
