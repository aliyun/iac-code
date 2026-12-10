# 网关型负载均衡 GWLB

GWLB（Gateway Load Balancer）是三层负载均衡，通过 IP 监听把所有端口流量分发给后端服务器组中的网络虚拟设备 NVA（Network Virtual Appliance），适合防火墙、入侵检测、流量镜像、深度报文检测等设备的高可用部署（[官方产品概述](https://help.aliyun.com/zh/slb/gateway-based-load-balancing-gwlb/product-overview/what-is-gateway-load-balancer-gwlb/)）。本页面向原生 ROS 模板中 `ALIYUN::GWLB::ServerGroup` 与 `ALIYUN::GWLB::Listener` 的选型、依赖和边界，不表示已验证库存、权限、部署结果或运行状态。

## 核心选型与操作判断

- 需要让流量先经过一组 NVA 再继续分发时，先规划 `ALIYUN::GWLB::ServerGroup` 后端池，再由 `ALIYUN::GWLB::Listener` 把 GWLB 实例与服务器组关联。后端类型、协议、调度、健康检查、优雅中断、成员和命名取舍见 [创建 GWLB 服务器组并接入后端](knowledge://clouds/aliyun/products/gwlb/server-group.md)。
- 服务器组生命周期与业务栈一致时，同栈创建资源，并在监听器中用 `Fn::GetAtt` 引用 `ServerGroupId`；由外部系统维护或多个栈共享时，用 String 参数承接已有服务器组 ID 并以 `Ref` 引用。装配顺序、条件化输出与易错边界见 [绑定 GWLB 监听器并选择引用方式](knowledge://clouds/aliyun/products/gwlb/listener-binding.md)。
- GWLB 实例本身的 ROS 资源类型未在已核对资料中确认。复用已有实例时用 String 参数传入 `LoadBalancerId`；确需同栈创建实例，先查官方 ROS 资源目录确认类型与字段，未确认前不虚构。
- Listener 只体现“实例 ↔ 服务器组”绑定关系。已核对属性中没有端口、协议或 `VpcId`，不要从 ALB/SLB 等其他负载均衡产品推断字段。
- 取资源 ID 分别使用 `ServerGroupId` 与 `ListenerId` 输出；两类资源输出清单不同，不能互套。

## 关键约束

- `ALIYUN::GWLB::ServerGroup` 必填 `VpcId`；默认 `ServerGroupType=Instance` 只能加入该 VPC 内的服务器。协议、调度和后端类型的已核对取值见服务器组专题。
- `ALIYUN::GWLB::Listener` 必填 `LoadBalancerId` 与 `ServerGroupId`，且二者不是 VPC ID，不能互相替代。
- `HealthCheckConfig`、`ConnectionDrainConfig`、`Servers`、`Tags` 的嵌套结构，以及被截断的字符集和释义，不在本页推断；查询入口与采信边界见 [核对 GWLB 字段与官方 schema](knowledge://clouds/aliyun/products/gwlb/field-verification.md)。

## 相关页面与查询顺序

- 先读本页与上述 GWLB 专题，确认产品字段、依赖和边界。
- 通用 ROS 模板结构、函数与条件写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数与 `AssociationProperty` / `AssociationPropertyMetadata` 规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品总导航见 [index.md](knowledge://clouds/aliyun/products/index.md)。
- 仍缺完整字段或需要核对截断项时，再查官方资源 schema 页。

## 官方来源

- [GWLB 产品概述](https://help.aliyun.com/zh/slb/gateway-based-load-balancing-gwlb/product-overview/what-is-gateway-load-balancer-gwlb/)
- [`ALIYUN::GWLB::ServerGroup` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-servergroup)
- [`ALIYUN::GWLB::Listener` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-listener)
