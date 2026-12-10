# 等待订单就绪（ALIYUN::BSS::WaitOrder）

- 返回主参考：[阿里云费用中心](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

模板中已产生订单、后续步骤需要等订单支付就绪后再继续时，用该资源承载等待环节；订单由外部流程产生、栈内只做等待与依赖编排时同样适用。该资源不产生新订单，只等待既有订单；购买动作由 `ALIYUN::BSS::ResourcePackage` 等购买资源或外部流程完成。

## 使用前提与适用条件

- `OrderIds` 必填，为订单 ID 列表，schema 约束至少 1 项（`Length Min: 1`）；ID 须对应已真实产生的订单，可来自同栈购买资源的 `OrderId` 输出或调用方传入。由调用方提供时用 ROS `Json` 类型参数承接列表。
- 就绪判定分两级：默认等待订单支付完成；仅当后续步骤依赖订单对应实例实际交付时，才设 `WaitForOrderProduced` 为 `true`（Boolean，默认 `false`），在等待支付后继续等待订单关联的 ROS 资源生产完成。
- `WaitForOrderProduced` 官方文档列出目前支持的资源包括 `ALIYUN::ECS::PrepayInstance`、`ALIYUN::RDS::PrepayDBInstance`、`ALIYUN::SLB::LoadBalancer`、`ALIYUN::VPC::EIP`；其他类型是否支持以官方文档为准，不据此推断。

## 删除行为取舍

`CancelOnDelete`（Boolean）默认 `true`：删除该资源时取消订单，已支付的订单忽略。若不希望删栈撤销订单（例如订单由调用方统一管理），显式设为 `false`。该开关只影响删除时的订单取消行为，不改变等待判定。官方约束明确不支持以子账号（RAM 用户）取消订单：计划依赖删除时取消订单的模板，须先确认部署身份满足该约束；子账号部署的栈不能指望删栈时自动取消未支付订单，需由主账号或订单管理流程另行处理，见[官方资源文档（英文版，含该约束原文）](https://help.aliyun.com/en/ros/developer-reference/aliyun-bss-waitorder)。

## 输出与后续引用

- 后续输出可用 `{"Ref": "<WaitOrder逻辑ID>"}` 作为值；后续资源通过 `Ref` 或 `DependsOn` 引用该资源建立依赖，即可在订单就绪后再执行。
- [官方资源文档](https://help.aliyun.com/en/ros/developer-reference/aliyun-bss-waitorder)返回值部分明确 `Fn::GetAtt` 为“无”：该类型没有可供 `Fn::GetAtt` 引用的输出属性，不要为其编写 `Fn::GetAtt`，后续引用一律用 `Ref`。后续步骤需要订单号等具体值时，从产生订单的资源获取（如 `ALIYUN::BSS::ResourcePackage` 的 `OrderId` 输出），WaitOrder 只承担等待与依赖编排。

## 常见示例：衔接资源包购买

场景：同栈先由 `ALIYUN::BSS::ResourcePackage` 订购资源包，再等待其订单支付完成，后续步骤依赖等待结果。`OrderIds` 取资源包的 `OrderId` 输出，ROS 通过该引用自动建立依赖；`CancelOnDelete` 显式 `false` 表示删栈时保留订单。

最短片段（占位符替换为业务模板中已声明的名称）：

```json
"<等待资源逻辑ID>": {
  "Type": "ALIYUN::BSS::WaitOrder",
  "Properties": {
    "OrderIds": [{"Fn::GetAtt": ["<资源包逻辑ID>", "OrderId"]}],
    "CancelOnDelete": false
  }
}
```

输出示例：`{"Ref": "<等待资源逻辑ID>"}`。订单由调用方提供时，`OrderIds` 改绑已声明的 `Json` 参数引用；资源包一侧的取值核对见[订购预付费资源包](knowledge://clouds/aliyun/products/bss/resource-package.md)。

## 易错点

- 把 WaitOrder 当作购买资源使用，或 `OrderIds` 为空列表、填入不存在的订单 ID。
- 以为支付完成后实例即已交付；需要交付完成才继续时必须启用 `WaitForOrderProduced`，并确认资源类型在官方支持列表内。
- 忽略 `CancelOnDelete` 默认 `true` 会在删除时取消未支付订单；要保留订单须显式设 `false`。
- 为 WaitOrder 编写 `Fn::GetAtt` 取属性：官方返回值为无，后续引用应使用 `Ref`，需要订单号时取自产生订单的资源；或在子账号（RAM 用户）部署下指望删栈自动取消未支付订单。

## 官方资料

- [ALIYUN::BSS::WaitOrder（ROS 资源定义：属性、等待行为与输出）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)
- [ALIYUN::BSS::WaitOrder（英文版，返回值与 CancelOnDelete 的 RAM 用户约束原文）](https://help.aliyun.com/en/ros/developer-reference/aliyun-bss-waitorder)
