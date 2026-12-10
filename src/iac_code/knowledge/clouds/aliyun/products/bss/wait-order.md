# 订单支付等待与删除联动

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

`ALIYUN::BSS::WaitOrder` 让栈等待 `OrderIds` 中既有订单支付完成，并可继续等待订单关联的 ROS 资源生产完成（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)）。它本身不创建订单、不产生新购买。典型场景：

- 订单已在控制台、其他栈或渠道创建，当前栈只需等待支付完成后再继续。
- 栈内先下单购买预付费资源（如[资源包](knowledge://clouds/aliyun/products/bss/resource-packages.md)或预付费 ECS/RDS），后续步骤必须在支付到账、资源生产完成后才能执行。

需要栈内直接下单购买资源包时改用 `ALIYUN::BSS::ResourcePackage`。复用已支付的历史订单时，先确认订单状态，不要为已完成支付的订单额外引入等待资源。

## 依赖与输入

`OrderIds`（List，必填）：待等待的订单 ID 列表，schema 约束 `Length.Min: 1`，空列表不满足。必须使用真实订单 ID，来源为同栈订单类资源的输出（如 `ALIYUN::BSS::ResourcePackage` 的 `OrderId`）、下单接口返回或控制台订单列表，不能猜测或复用示例值。

## 删除行为决策（CancelOnDelete）

`CancelOnDelete`（Boolean，可选）控制删除该资源（如删栈）时是否取消对应订单，默认 `true`；已支付的订单被忽略，不受取消影响。

- 订单由本栈流程产生、希望删栈时一并清理未支付订单：保留默认 `true`，或按用户明确要求显式写入。
- 订单来自栈外、希望删栈后保留待支付订单继续支付：显式设为 `false`。
- 无论取值如何，该开关都不能取消已支付订单；退款与退订按对应订单和产品的规则处理，删栈不必然退款。
- RAM 用户不能取消订单（[官方英文资源定义](https://help.aliyun.com/en/ros/developer-reference/aliyun-bss-waitorder)）；以 RAM 身份部署时，不要预期删除联动能取消未支付订单。

## 等待生产完成（WaitForOrderProduced）

`WaitForOrderProduced`（Boolean，可选）默认 `false`，只等待订单支付；设为 `true` 时，支付完成后还会等待订单关联的 ROS 资源生产完成。官方文档当前列出的支持类型为 `ALIYUN::ECS::PrepayInstance`、`ALIYUN::RDS::PrepayDBInstance`、`ALIYUN::SLB::LoadBalancer`、`ALIYUN::VPC::EIP`；支持范围会随产品更新，使用前以官方资源定义为准，不要假设所有资源类型都受支持。目标资源类型不在支持范围内时，等待生产完成不会覆盖该资源，编排前先核对官方支持列表。

## 输出与引用边界

栈输出可以用 `Ref` 引用该资源；官方资源目录未为该类型列出 `Fn::GetAtt` 输出属性，需要输出或引用时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)，不要臆造属性名。

## 易错边界

- 把下单成功当作已支付或资源已生产，跳过等待直接依赖后续资源。
- 混淆两类资源：`ALIYUN::BSS::WaitOrder` 只等待既有订单，`ALIYUN::BSS::ResourcePackage` 创建即真实购买。
- 等待的是订单支付与资源生产状态，不代表用量抵扣或账单结算已验证。
