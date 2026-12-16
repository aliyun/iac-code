# 按接入对象判断是否发布终端节点服务

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

典型场景：需要从 VPC 或已连通该 VPC 的本地数据中心私网访问某个服务，准备套用“发布终端节点服务＋创建终端节点”的同一套模板。官方[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)按接入对象区分两类场景：访问已集成私网连接的阿里云服务，以及共享用户自建服务。两类场景的发布责任、服务名称来源与配置责任不同，先分清接入对象再决定声明哪些资源。

## 判断顺序

1. **明确接入对象与自身角色**：要访问的是阿里云服务，还是用户自建服务；自建服务再分清本方是发布该服务的提供方，还是接入他方已发布服务的使用方。发布终端节点服务的责任只落在自建服务的提供方，接入方不因“目标是自建服务”就要发布服务。
2. **核对集成范围**：目标是阿里云服务时，按官方[集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)清单核对该服务与目标地域是否已集成，以及是否处于公测、需要申请或授权。清单说明创建终端节点时若无法选择该服务，应联系服务提供方确认账号已加入该服务的白名单授权。清单之外或无法核实的服务，不得写成“已集成私网连接”。
3. **选择分支**：已集成的阿里云服务走分支一，只创建终端节点；本方构建并共享的自建服务走分支二，由本方作为提供方先发布、使用方后接入；接入其他账号已发布的自建服务属分支二的消费侧，本方只声明终端节点，服务标识由对端提供方给出，不在消费侧发布服务或挂载后端。
4. **两条分支都不成立时**：目标阿里云服务不在集成清单内或集成状态无法核实时，不要改用分支二凑套模板——分支二发布的是用户自己 VPC 内已存在、支持 PrivateLink 的后端负载均衡实例，不能把阿里云服务当作自建后端发布。此时回到该服务自身的接入文档确认私网访问方式，并把集成范围与连通性保留为未核实项。

## 分支一：访问已集成私网连接的阿里云服务

- **责任方**：阿里云是服务提供方，发布动作由阿里云完成；用户只是服务使用方。
- **要声明的资源**：只在使用方 VPC 声明 `ALIYUN::PrivateLink::VpcEndpoint`，不声明 `ALIYUN::PrivateLink::VpcEndpointService` 或 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`。发往该终端节点的请求经 PrivateLink 转发至相应阿里云服务；终端节点结构、可用区与交换机依赖见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- **服务名称来源**：创建终端节点时用 `ServiceName` 指定阿里云服务名称，取值以清单中对应服务与地域的条目为准，不是自建服务名，也不能在创建前臆造固定值。清单中的名称前缀并不统一：既有 `com.aliyuncs.privatelink.<地域>.<服务>` 形式，也有 `com.aliyuncs.dashscope` 等其他前缀，个别服务按实例给出名称。这些只是常见示例，不能当成通用命名规则或校验白名单。
- **前置条件**：目标服务与地域确已集成，申请或授权要求按清单与该服务接入文档核对；使用方 VPC、交换机、安全组就绪；本地数据中心客户端先经高速通道、VPN 网关或云企业网等组网产品与该 VPC 建立网络连接，再经 VPC 内的终端节点访问。未核实的集成范围或连通性不得写成已支持。
- **访问控制在使用方侧**：接口终端节点可选设置终端节点策略与安全组，控制哪些客户端资源能访问；反向终端节点用安全组控制阿里云服务可访问的客户端范围；网关型负载均衡终端节点 GWLBe 通过自定义 VPC 路由策略控制。这些是使用方侧配置，不同于自建服务提供方的账号白名单。

## 分支二：共享用户自建服务

- **责任方**：用户在阿里云上构建服务并作为服务提供方发布，其他阿里云用户是服务使用方；使用方按提供方给出的服务名称接入，不承担发布责任。
- **要声明的资源**：提供方在自己 VPC 声明 `ALIYUN::PrivateLink::VpcEndpointService`，选择网络型负载均衡 NLB、传统型负载均衡 CLB 或应用型负载均衡 ALB 作为服务资源；后端晚于服务确定或挂载关系需独立管理时，用 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 增量挂载。使用方再在自己 VPC 创建接口终端节点接入。
- **后端实例与地域限制**：同地域共享支持公网和私网类型的 NLB、公网和私网类型的 ALB，以及按量付费的私网 CLB；跨地域共享由提供方启用远程访问地域，且服务资源须至少部署在两个可用区。见[同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- **后端类型落到模板**：产品场景支持的 NLB/CLB/ALB 不等于目标 ROS schema 的完整取值白名单。`Resource[].ResourceType` 与服务级 `ServiceResourceType` 的层级、常见示例与差异见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，独立挂载的字段见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)；输入绑定、类型与返回核对见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)，均以目标 schema 为准。
- **服务名称来源**：服务创建后生成的 `ServiceName` 或 `ServiceId`，同栈用 `Fn::GetAtt` 引用，跨栈或跨账号用参数传递，不是阿里云服务清单里的名称。终端节点侧 `ServiceId` 与 `ServiceName` 二选一，不同时填写。
- **前置条件**：后端实例已存在、支持 PrivateLink、满足上述地域与类型限制且已挂载；提供方 `User` 白名单包含使用方账号；`AutoAcceptEnabled` 为 `false`（默认值）时连接需提供方审批；同地域接入时使用方可用区与后端可用区有交集。逐项前提与排查顺序见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- **责任划分**：提供方负责后端资源、账号白名单、连接审批、默认连接带宽与计费方；使用方负责终端节点所属 VPC、交换机、安全组与客户端访问域名。

## 容易踩什么坑

- 访问阿里云服务却套用自建发布模板：多声明终端节点服务与挂载资源、虚构后端与白名单，把阿里云已完成的发布责任错放到用户侧。
- 共享自建服务却只创建终端节点：没有已发布的服务，使用方没有可关联的服务名称，接入不成立。
- 接入他方已发布的自建服务时套用提供方模板：消费侧只需终端节点与对端给出的服务标识，重复声明终端节点服务与挂载会多出无人接入的服务和后端挂载关系。
- 混用两类服务名称来源：阿里云服务名称出自官方清单，自建服务名称出自提供方服务输出，二者不可互换或臆造；也不要把清单中的某个名称示例当成所有服务与地域通用的格式。
- 把未核实的服务、地域或连通性写成已支持：集成范围以官方清单为准，本地数据中心到 VPC 的组网与端到端连通性需另行核实；模板或结构校验只确认类型、层级、引用与依赖，不验证这些前提。
- 把产品场景支持的 NLB/CLB/ALB 直接当作目标 schema 的完整枚举，或把服务级类型与列表项后端类型混用。
- 把网关终端节点与 PrivateLink 接口终端节点混为一谈：官方说明网关终端节点不依赖 PrivateLink，仅支持访问有限的阿里云服务。
- 把“仅消费外部服务时不声明服务”误推为消费场景不需要任何资源：使用方仍需创建 `ALIYUN::PrivateLink::VpcEndpoint`。

## 边界

官方正文另有“访问网络虚拟设备”场景（涉及网关型负载均衡），其发布判断不在本页两条分支内，本页不展开，细节以官方文档为准。反向终端节点与 GWLBe 的准入与可用条件以目标 schema 和官方文档为准，见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 来源

- [什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)：场景一（访问阿里云服务）与场景二（共享用户自建服务）的责任划分、服务名称指定方式、其他阿里云用户在自己 VPC 指定服务名称创建接口终端节点的消费侧做法、NLB/CLB/ALB 后端与白名单授权，以及网关终端节点不依赖 PrivateLink 的说明。
- [集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)：已集成服务与地域、阿里云服务名称、公测与白名单授权要求的核对入口。
- [同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)：支持的服务资源类型与计费方式、跨地域共享的可用区数量要求。
- [ALIYUN::PrivateLink::VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[ALIYUN::PrivateLink::VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：目标 schema、属性约束与输出属性。
