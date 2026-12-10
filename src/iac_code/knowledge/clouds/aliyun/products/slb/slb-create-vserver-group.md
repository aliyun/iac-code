# 创建 CLB 虚拟服务器组

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

本页依据 [ALIYUN::SLB::VServerGroup schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-vservergroup) 展开经典型 CLB 虚拟服务器组的创建与引用判断。

## 何时采用

- 后端项需要各自 `Port` 与 `Weight`，或要把一组后端独立成可复用服务器组时，使用 `ALIYUN::SLB::VServerGroup`。
- 资源依赖 `Properties.LoadBalancerId`；监听通过 `Properties.VServerGroupId` 选择组。
- 同一监听在默认服务器组与虚拟服务器组之间的选择规则见 [配置 CLB 监听](knowledge://clouds/aliyun/products/slb/slb-configure-listener.md)。

## 操作决策

- `LoadBalancerId` 与 `VServerGroupName` 必填。
- `BackendServers` 为对象列表，每项 `ServerId` 必填、`Port` 必填且取 1~65535、`Weight` 取 0~100，可选 `Type`（常见示例 `ecs`、`eni`）、`Description`、`ServerIp`。
- 单次最多 20 台后端；保持给定顺序，在父属性处整体表达。
- 监听引用同栈虚拟服务器组时用 `Fn::GetAtt` 获取 `VServerGroupId`，不要写固定字符串；复用已有组时通过无默认值参数引用组 ID。
- 合法 `Fn::GetAtt` 属性为 `VServerGroupId`、`BackendServers`、`LoadBalancerId`、`Arn`。
