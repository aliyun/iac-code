# 选择 Milvus 产品能力

本页说明何时采用阿里云向量检索服务 Milvus 版，以及产品能力与 ROS 资源声明的边界。字段级定义以[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance)为准。

## 何时采用

- 需要托管向量数据库承载向量集合、相似性检索或 AI 应用数据层，且希望由阿里云托管服务组件时，评估本产品。官方描述其为 Serverless Milvus 全托管服务，100% 兼容开源 Milvus。
- 业务重视弹性扩展、全链路监控告警或可视化运维时，可把官方产品指南中的这些能力纳入选型；Attu 是官方提到的可视化工具，适合管理操作，不是基础设施声明方式。
- 已有 Milvus 实例满足容量、版本、网络与安全要求时，优先复用；只有需要独立实例、独立生命周期或新部署形态时再创建。

## 依赖与边界

- 采用本产品不等于自行编排 Milvus 组件。需要把实例纳入 ROS 时，声明 `ALIYUN::Milvus::Instance`，由服务接收实例与网络等配置；组件规格仍通过 `Components` 按官方结构传入。
- 产品能力是否已在具体实例、版本或地域开放，以产品文档和控制面为准；本页不把产品宣传能力推断为某个 ROS 属性的默认值或校验规则。
- `AiFunction`、`Configuration`、备份、加密等可选能力只有改变实例形态、费用、安全或运维方式时才需要写入，具体判断见主入口链接的对应专题。

## 容易踩的坑

- “托管 Milvus”与“用 ECS 自建开源 Milvus”运维边界不同；若目标就是本产品，不要用计算资源模板替代 `ALIYUN::Milvus::Instance`。
- Attu 可视化管理与 ROS 资源声明不能互相替代：前者面向产品操作，后者面向资源栈编排。
- 官方产品指南描述的是服务能力，不应直接推导出 ROS 属性层级、默认值或字段组合；写入模板前仍须核对资源定义。

## 官方来源

- 产品定位、兼容性、弹性、监控告警与 Attu：https://help.aliyun.com/zh/milvus/
- ROS 资源类型与字段定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance
