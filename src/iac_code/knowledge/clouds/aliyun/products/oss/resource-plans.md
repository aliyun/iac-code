# OSS 存储包与下行流量包估价

先核对抵扣对象和覆盖地域。标准存储包区分本地冗余与同城冗余，按容量抵扣。包月周期型外网下行流量包按月重置，每月 1 日恢复额度，余量不结转。购买年限决定有效期，不能把每月额度当作多年合计。地域包与中国内地通用包分别核价，不能用共享流量包或 CDN 回源包代替。[抵扣范围与周期](https://help.aliyun.com/zh/oss/resource-plan/)

## 规划期只读询价

1. 用 BSS OpenAPI [DescribeResourcePackageProduct](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-describeresourcepackageproduct) 查询 `ProductCode=ossbag`。按业务和地域匹配 `PackageTypes.PackageType[].Code`，在该类型下按展示容量选 `Specifications.Specification[]`。同名容量的规格值可能不同，传接口返回的 `Value`，不要从展示名截取数字。
2. 从该规格的 `AvailableDurations` 选择时长与单位。用 [GetResourcePackagePrice](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-getresourcepackageprice) 按 `ProductCode`、`PackageType`、`Specification`、`Duration`、`PricingCycle` 和订单类型分别询价。新购用 `BUY`，已有资源包续费用 `RENEW` 与对应 `InstanceId`。成功时核对 `Data.TradePrice` 和币种，不在方案规划阶段调用 ROS 模板精确询价。
3. 一次购买多年按同期限报价。逐年续购按各期价格合计，未来续费价未知时只能按当前年价不变作条件估算，不能冒充锁价。混合方案按各包实际购买方式分别计算。
4. 询价失败或规格、期限不匹配时标为待确认。只列已核实项小计和缺项，不填猜测金额，不将小计或其他期限报价作为完整预算。
