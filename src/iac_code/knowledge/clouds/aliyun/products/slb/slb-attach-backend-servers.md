# 挂载 CLB 默认后端

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

本页依据 [ALIYUN::SLB::BackendServerAttachment schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-backendserverattachment) 展开经典型 CLB 默认服务器组的后端挂载决策。

## 何时采用

- 监听使用默认服务器组、后端可共享一个端口时，用 `ALIYUN::SLB::BackendServerAttachment` 挂载已有 ECS、ENI 或 ECI。
- 资源依赖 `Properties.LoadBalancerId`；后端端口由监听的 `BackendServerPort` 指定，不在附件资源中重复表达。
- 后端需要各自端口、权重或独立分组时，改用虚拟服务器组。

## 操作决策

- `BackendServerList` 为实例 ID 引用列表，可搭配同顺序的 `BackendServerWeightList`；未提供权重时默认 100。
- `BackendServers` 为对象列表，每项 `ServerId` 必填、`Weight` 必填且取 0~100，可选 `Type`（常见示例 `ecs`、`eni`、`eci`）、`ServerIp`、`Description`（1~80 字符）。
- 两种表达同时出现时，`BackendServers` 生效而 `BackendServerList` 被忽略；新配置只使用一种表达，不依赖该优先级，调整既有配置先核对原始表达。
- 单次最多挂载 20 台后端；保持给定顺序，在父属性处整体表达，不拆散或重排。
- 同栈后端可引用资源输出；复用已有后端时通过无默认值参数引用 ID，不硬编码。
- 合法 `Fn::GetAtt` 属性为 `BackendServers`、`LoadBalancerId`。
