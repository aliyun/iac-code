# 云工开物学生优惠券用于按量 ECS

## 使用前先核对时效

云工开物学生代金券的按量 ECS 规则最近核验于 **2026-12-29**。距核验日超过 **7 天**（按北京时间）或用户反馈与下文不符时，必须先调用 `web_fetch` 读取[学生权益专区](https://university.aliyun.com/buycenter)，从返回的「按量付费更灵活 → 详见活动规则」核对完整规格清单、付费方式、停机模式、带宽和系统盘限制，再判断能否抵扣或推荐规格。未能核实时请用户提供活动规则弹窗的截图或文字，不凭旧清单判断。

商品卡片和通用券信息不能代替活动规则。新购按最新规则判断，历史费用按消费当时的规则核对。规则未核实时可先报未抵扣价格，不估算用券时长。

## 判断能否用券

仅当用户或券信息明确指向云工开物学生优惠券（含学生专属代金券、抵扣金）时使用本规则。按[优惠券指南](knowledge://clouds/aliyun/products/bss/coupons.md)核实账户里的券。即使 `SuitItemType=all` 且商品列表为空，仍须逐项核对活动条件。

## 按量 ECS 准入条件

以下条件必须同时满足。按完整实例规格 ID 匹配，同一 GPU 型号或实例族的其他规格不自动适用。推荐 GPU 前按[规格核实指南](knowledge://clouds/aliyun/products/ecs/gpu-availability.md)调用 `DescribeInstanceTypes`，按完整 ID 核对卡型、卡数、显存、核数和内存，不能从活动清单推算硬件参数。

- GPU 实例规格（先读文首核验日期，超过 7 天须重查学生权益专区活动规则）包括 `ecs.gn5-c4g1.xlarge`、`ecs.gn6i-c4g1.xlarge`、`ecs.gn6i-c16g1.4xlarge`、`ecs.gn6v-c8g1.2xlarge`、`ecs.gn7i-c8g1.2xlarge`、`ecs.gn7i-c32g1.16xlarge`。
- 其他指定规格（先读文首核验日期，超过 7 天须重查学生权益专区活动规则）包括 `ecs.g9i.3xlarge`、`ecs.e-c1m1.large`、`ecs.e-c1m2.large`、`ecs.e-c1m4.xlarge`、`ecs.u1-c1m1.2xlarge`、`ecs.u1-c1m2.large`、`ecs.u1-c1m4.xlarge`、`ecs.u2a-c1m1.large`、`ecs.u2a-c1m1.xlarge`、`ecs.u2a-c1m2.large`、`ecs.u2a-c1m2.xlarge`、`ecs.u2a-c1m4.large`、`ecs.u2a-c1m4.xlarge`、`ecs.c7.large`、`ecs.c7.xlarge`、`ecs.c7a.2xlarge`、`ecs.c7a.4xlarge`。
- 普通按量付费，排除抢占式实例。包年包月另看专区对应规则。开启节省停机模式后，停机期间费用不能继续抵扣，普通停机模式不受此限制。
- ECS 自带公网 IP 采用固定带宽计费（`PayByBandwidth`），带宽 1–10 Mbps。按使用流量计费（`PayByTraffic`）即使设置了相同的带宽上限也不符合。[独立 EIP 单独计费](https://help.aliyun.com/zh/ecs/user-guide/convert-the-public-ip-address-of-an-instance-in-a-vpc-to-an-eip)，不能用它的带宽替代实例公网条件或直接计入学生券抵扣预算。
- 系统盘不超过 200 GiB，仅支持 ESSD AutoPL、ESSD 云盘、ESSD Entry。实例符合准入条件后，仍要按计费项核对抵扣范围。单独核对数据盘等附加费用，不能由系统盘合规推断整机全免。

## 选型与改配

任一条件不符就明确告知原配置不能按此活动抵扣，列出不符项，不能用券余额除以原价估算可用时长。用券是选型要求时，先从指定规格中筛选满足业务需求的配置，再核实地域库存、规格参数和价格。说明替代方案的配置差异，保留带宽计费方式和系统盘约束。若无匹配项，说明需要放宽哪项要求，不能默认改为自费下单。
