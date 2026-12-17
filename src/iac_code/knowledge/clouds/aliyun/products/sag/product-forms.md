# SAG 产品形态与选型

## 何时采用

SAG 面向企业广域网接入与云网融合。选型先区分“固定站点出口”和“终端客户端接入”，再决定采用硬件 CPE、镜像 vCPE 或 App；不要只按资源是否可创建来选择形态。产品定位与三种形态见[智能接入网关产品概览](https://help.aliyun.com/zh/sag/product-overview/what-is-sag)。

## 固定站点接入

- 硬件 CPE：适合有实体出口和本地设备的站点，例如本地 IDC、分支或门店。具体设备型号、端口、带宽与安装要求以 SAG 产品指南为准。
- 镜像 vCPE：适合以软件镜像方式在本地服务器或云主机上部署站点出口的场景。部署平台、镜像与宿主机要求同样以官方产品文档为准。
- 硬件 CPE 与 vCPE 的 ROS 资源化创建不在本入口已核实范围内；需要模板化管理时，先查询官方 ROS 资源目录和目标资源 schema。

## 终端客户端接入

- App 形态面向电脑、手机等终端直接上云，SAG APP 实例管理客户端账号配额、每月免费流量与订阅，ROS 资源为 `ALIYUN::SAG::App`。
- 终端接入的系统版本兼容性核对、订购决策、支付方式与输出选择见[创建 SAG APP 客户端接入实例](knowledge://clouds/aliyun/products/sag/app-instance.md)。

## 容易踩的坑

- 不要用 App 实例承担站点 CPE 或 vCPE 的网络出口职责；它的定位是终端接入。
- 不要把本页的形态判断当成设备规格表。设备型号与带宽未在本页展开，采用前查询 SAG 产品指南；App 客户端系统版本支持范围与订购前兼容性核对见[创建 SAG APP 客户端接入实例](knowledge://clouds/aliyun/products/sag/app-instance.md)。
- 站点形态与 ACL 访问控制可以同时存在，但是否绑定由官方规则或关联资源决定；不要因为业务上“配套”就臆造资源依赖，详见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。

返回产品入口：[智能接入网关 SAG 产品入口](knowledge://clouds/aliyun/products/sag/sag.md)。
