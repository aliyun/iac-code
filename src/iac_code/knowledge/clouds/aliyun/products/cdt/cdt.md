# 云数据传输 CDT（Cloud Data Transfer）

云数据传输 CDT 是阿里云对云上网络带宽与流量统一计费的功能实体：把互联网公网流量和专线私网流量统一汇总、统一计费，解决用量与费用分散在多款云产品、购买和运维对账不便的问题；提供免费额度、按量计费、阶梯计费等灵活优惠的计费方式（[什么是云数据传输CDT](https://help.aliyun.com/zh/cdt/product-overview/what-is-cdt)、[产品文档](https://help.aliyun.com/zh/cdt/)）。CDT 本身不创建网络资源，在 ROS 中可编排的是预购流量容量的资源包 `ALIYUN::CDT::ResourcePackage`。

## 核心选型

- 只需要把多产品公网/专线流量统一结算、享受免费额度或阶梯优惠时，使用 CDT 自身计费方式即可，不必为此声明 ROS 资源；计费方式的开通与优惠细节以官方产品文档为准。
- 需要预购流量容量时，用 `ALIYUN::CDT::ResourcePackage` 新购 CDT 资源包：`Capacity`（容量）、`Pack`（规格）、`Region`（生效区域组）必填，可由调用方参数传入；创建成功后可输出订单标识 `OrderId` 与资源包实例标识 `InstanceId`（[ROS 资源参考](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdt-resourcepackage)）。
- 新购还是沿用已有资源包：声明该资源即发起一次新购并产生订单，官方 schema 未提供导入或绑定已有资源包的属性；已有资源包足够覆盖用量时不要重复声明。判断与取值确认见[购买 CDT 资源包](knowledge://clouds/aliyun/products/cdt/resource-package.md)。
- 资源可独立声明，官方 schema 未列出对其他 ROS 资源类型的依赖，也没有属性间的条件联动。套餐价格与售卖情况以官方询价和文档为准，本页不记录实时数据。

## 关键约束（选型级）

- `Region` 是 CDT 区域组枚举（如 `chinese-mainland`），不是 `cn-hangzhou` 这类常规地域 ID，混用会校验失败。
- `Capacity` 为整数且受官方范围约束；`Pack` 无公开固定枚举，取值须来自官方询价结果，不能凭记忆填写。
- `ISP` 为可选属性，仅在用户明确要求且取值经官方 schema 核实时写入。

完整取值范围、区域组清单、参数类型匹配与最短局部写法见[购买 CDT 资源包](knowledge://clouds/aliyun/products/cdt/resource-package.md)；按环境条件创建、输出写法与交付核对见[条件创建资源包与交付核对](knowledge://clouds/aliyun/products/cdt/resource-package-delivery.md)。

## 属性核对顺序

字段、类型与约束先查本页与上述专题（离线可用）；未覆盖或怀疑版本差异时查 ROS `GetResourceType` 官方 schema（查询须带具体资源类型），产品说明与套餐取值用官方文档搜索和询价确认。瞬时元数据错误短暂等待后原样重试一次，仍失败则如实报告并依据已核实的离线结论继续；网络不可用时回退离线知识，不臆造取值。工具选择、调用参数与故障分支见[条件创建资源包与交付核对](knowledge://clouds/aliyun/products/cdt/resource-package-delivery.md)。

## 相关导航

- 产品知识与专题导航：[index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
