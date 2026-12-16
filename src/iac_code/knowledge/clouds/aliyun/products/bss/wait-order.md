# 订单支付等待与删除联动

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

`ALIYUN::BSS::WaitOrder` 等待既有订单支付完成，本身不创建订单、不产生新购买，也不是订单查询资源（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)）。适合订单已在控制台、其他栈或下单接口创建，当前栈只需等支付后再继续；也可承接同栈下单资源输出的真实订单 ID。已支付订单无需等待；确需新购资源包改用 `ALIYUN::BSS::ResourcePackage` 订购。

## 字段语义与输入承接

本页已核对[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)；常规选型、绑定与自查读完本页即可作答，字段冲突、缺项或需完整范围时再查官方定义。官方文档临时不可达不等于类型或属性不受支持，先按本页事实作答并说明未复核项。

- `OrderIds`（List，必填，最少 1 个）：只承接真实订单 ID，来源可为 `ALIYUN::BSS::ResourcePackage` 的 `OrderId`、下单接口返回或控制台订单列表，不能猜测或复用示例值。List 用 `Json` 承接，订单 ID 需脱敏时开启 `NoEcho`。
- `CancelOnDelete`（Boolean，可选，默认 `true`）：删除资源或删栈会尝试取消列表中的未支付订单，已支付订单被忽略，不必然退款或退订；栈外待支付订单仍需支付时，创建等待配置就显式设为 `false`。RAM 用户（子账号）暂不支持取消订单，这是产品限制，不要把取消失败当作保留订单的保护机制。Boolean 用 `Boolean` 承接，不用 String 或字符串字面量；限定单一布尔取值的外部输入用无 `Default` 的参数加 `AllowedValues` 承接，数组元素保持布尔字面量，不改成字符串。
- `WaitForOrderProduced`（Boolean，可选，默认 `false`）：省略时只等到订单支付完成；下游确实依赖生产完成才显式设 `true`，开启后付款完成还会等待订单关联的 ROS 资源生产完成。官方当前以“包括”列明 `ALIYUN::ECS::PrepayInstance`、`ALIYUN::RDS::PrepayDBInstance`、`ALIYUN::SLB::LoadBalancer`、`ALIYUN::VPC::EIP`，不是穷尽清单；未列明组合（含 `ALIYUN::BSS::ResourcePackage`）只把等待当付款门槛，不承诺生产完成，实例与抵扣状态用真实订单和账单核实。多订单场景不要假设生产等待只覆盖部分订单，生产就绪仍按资源侧逐单核实。
- 三项属性的“允许更新”均为否：迁入订单、更换列表、调整删除联动或生产等待开关不能按原地更新处理；规划替换前先确认旧配置删除时的取消联动，必须保留的栈外待支付订单在新配置创建时就显式 `CancelOnDelete: false`。

## 输出与排障边界

官方返回值部分明确 `Fn::GetAtt` 无：该类型没有可取属性输出，三个输入属性也不会变成输出。不要用 `Fn::GetAtt` 取支付状态、订单号、实例 ID 或资源 ID；`OrderId` 是下单资源输出与等待节点输入来源，不是等待节点返回属性。栈输出可以用 `Ref` 引用该资源，但官方未说明取值语义，不要解释为订单号、支付状态或资源标识。支付状态按真实订单 ID 到费用与成本控制台或下单渠道核实；生产状态与资源标识从关联资源侧取值，例如资源包实例 ID 取 `ALIYUN::BSS::ResourcePackage` 的 `InstanceId`。没有可核实来源时保留待确认，不用等待成功替代支付或生产完成。

排查输入绑定时，先认准调用方指定的资源逻辑 ID：若调用方用业务名指派本类型节点，该业务名就是 `Resources` 中的键，ROS 类型名不是节点 ID，也不要自行另起名；未单独指定参数名时，参数名与属性引用围绕这个逻辑 ID 核对。官方无 `Fn::GetAtt` 输出，下游 `Ref` 与输出以该逻辑 ID 为锚。再逐项核对参数名与 `Ref` 目标：`OrderIds` 只承接订单 ID，不混入 `ProductCode`、`Specification` 等下单输入；下游依赖指向等待节点，不指向下单资源、属性名或 ROS 类型名。交付开关只决定节点和输出是否启用，不改变 `CancelOnDelete` 或 `WaitForOrderProduced`；条件未放行时不能当作支付或生产完成证据。

## 易错边界

- 把下单成功当作已支付或已生产，跳过等待直接依赖后续资源。
- 把默认 `false` 的生产等待当作已开启，或把官方“包括”的列明范围当穷尽清单。
- 需要保留栈外未支付订单却依赖默认删除取消，或忽视子账号暂不支持取消的限制。
- 从等待节点取任何 `Fn::GetAtt` 属性；官方无返回值。
- 把交付开关放行当作支付或生产完成证据，或下游引用误指向下单资源、属性名或类型名而不是等待节点。
- 把 ROS 类型名或自行另起的名称当作资源逻辑 ID，导致参数名、下游 `Ref` 与输出引用整体错位。
- 把三项属性当可原地更新，或替换旧等待配置时忽视其删除联动。
