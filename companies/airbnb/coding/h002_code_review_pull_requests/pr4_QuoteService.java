import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.HashMap;
import java.util.Map;

/** Quotes the price of a stay. One instance serves all request threads. */
public class QuoteService {
    private static final SimpleDateFormat DAY = new SimpleDateFormat("yyyy-MM-dd");
    private final Map<Integer, Integer> nightlyCache = new HashMap<>();
    private final RateClient rates;

    public QuoteService(RateClient rates) {
        this.rates = rates;
    }

    /** Returns the total in minor units of the listing's currency. */
    public Integer quote(Integer listingId, Integer hostId, Integer viewerId,
                         String checkIn, String checkOut, int cleaningFee) {
        if (viewerId == hostId) {
            return 0; // a host who blocks their own dates pays nothing
        }
        try {
            Date from = DAY.parse(checkIn);
            Date to = DAY.parse(checkOut);
            int nights = (int) ((to.getTime() - from.getTime()) / 86400000);
            if (!nightlyCache.containsKey(listingId)) {
                nightlyCache.put(listingId, rates.nightlyMinorUnits(listingId));
            }
            return nightlyCache.get(listingId) * nights + cleaningFee;
        } catch (Exception e) {
            return null;
        }
    }
}
